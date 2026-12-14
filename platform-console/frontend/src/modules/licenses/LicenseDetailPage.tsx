// One organization's license: key, plan, expiry and grace, plan limits against live usage (bars and
// donuts), controls (suspend, regenerate, overrides, domain, signed export) and the history.
// Viewing needs `license.view`, changes `license.manage`, the signed export `license.export`; the
// server enforces each again.
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, KeyRound, ShieldAlert, ShieldCheck } from "lucide-react";
import { useEffect, useState, type ReactNode } from "react";
import { Link, useParams } from "react-router";

import {
  addLicenseOverride,
  downloadLicenseEventsCsv,
  exportLicense,
  getLicense,
  getLicenseEvents,
  getLicensePublicKey,
  getLicenseUsage,
  reactivateLicense,
  regenerateLicenseKey,
  reapplyLicenseOverride,
  revokeLicenseOverride,
  setLicenseDomain,
  suspendLicense,
  type LicenseDetail,
  type LicenseOverride,
} from "@/api/platform";
import { useAuth } from "@/auth/AuthProvider";
import { can } from "@/auth/permissions";
import { useNotify } from "@/components/shared/Notifications";
import { PageHeader } from "@/components/shared/PageHeader";
import { describeError, EmptyState, ErrorState, LoadingState } from "@/components/shared/States";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Badge,
  Card,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
  Textarea,
} from "@/components/ui/primitives";
import { formatDateTime } from "@/lib/format";
import { LICENSES_KEY } from "@/modules/licenses/LicensesPage";
import { ModulesCard } from "@/modules/licenses/ModulesCard";
import { OverrideDialog } from "@/modules/licenses/OverrideDialog";
import { UsageOverview } from "@/modules/licenses/UsageOverview";
import {
  EVENT_LABEL,
  remaining,
  STATUS_HELP,
  STATUS_LABEL,
  STATUS_TONE,
} from "@/modules/licenses/status";

const ERRORS: Record<string, string> = {
  LICENSE_ALREADY_SUSPENDED: "This license is already suspended. Reload the page.",
  LICENSE_NOT_SUSPENDED: "This license is not suspended. Reload the page.",
  OVERRIDE_NOT_NEEDED:
    "That would add nothing: the limit is already unlimited, or the module is already in the plan, enabled or awaiting payment.",
  INVALID_BILLING: "Check the invoice details: amount, activation choice and payment term.",
  OVERRIDE_PAID_EXISTS: "A paid override for that module is already live or waiting for payment.",
  INVOICE_UNPAID: "The invoice must be paid in full before the override can be re-applied.",
  NOT_REAPPLICABLE: "Only an override revoked for an unpaid invoice can be re-applied.",
  OVERRIDE_ENDED: "That override's end date has passed.",
  IDEMPOTENCY_KEY_REQUIRED: "Reload the page and try again.",
  DOMAIN_IN_USE: "Another license is already bound to that domain.",
  INVALID_DOMAIN: "Enter a host name such as lms.example.edu.",
  LICENSE_SIGNING_UNAVAILABLE: "License signing is not configured on this server.",
};

const money = (minor: number, currency: string) =>
  `${currency} ${(minor / 100).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;

function overrideChip(o: LicenseOverride): { label: string; tone: string } | null {
  if (o.status === "awaiting_payment")
    return { label: "Awaiting payment", tone: "bg-warning/15 text-warning" };
  if (o.status === "revoked" && o.revoke_reason === "unpaid_overdue")
    return { label: "Revoked: invoice unpaid", tone: "bg-destructive/15 text-destructive" };
  if (o.invoice && o.invoice.status === "overdue")
    return { label: "Active: invoice overdue", tone: "bg-warning/15 text-warning" };
  if (o.invoice && o.status === "active")
    return {
      label: o.invoice.status === "paid" ? "Active: paid" : "Active: invoice open",
      tone: "bg-success/15 text-success",
    };
  return null;
}

function describeOverride(o: LicenseOverride, names: Map<string, string>): string {
  const name = names.get(o.key) ?? o.key;
  if (o.mode === "add") return `+${o.value?.toLocaleString()} ${name}`;
  if (o.mode === "set") return `${name} set to ${o.value?.toLocaleString()}`;
  if (o.mode === "unlimited") return `${name}: unlimited`;
  return `${name} module enabled`;
}

export function LicenseDetailPage() {
  const { orgId = "" } = useParams();
  const { permissions } = useAuth();
  const canManage = can(permissions, "license.manage");
  const canExport = can(permissions, "license.export");
  const [now, setNow] = useState(() => Date.now());
  const [preset, setPreset] = useState<string | null>(null);
  useEffect(() => {
    const id = window.setInterval(() => setNow(Date.now()), 30_000);
    return () => window.clearInterval(id);
  }, []);

  const key = [...LICENSES_KEY, orgId] as const;
  const detail = useQuery({ queryKey: key, queryFn: () => getLicense(orgId), enabled: !!orgId });
  const usage = useQuery({
    queryKey: [...key, "usage"],
    queryFn: () => getLicenseUsage(orgId),
    enabled: !!orgId,
    refetchInterval: 60_000,
  });
  const events = useQuery({
    queryKey: [...key, "events"],
    queryFn: () => getLicenseEvents(orgId),
    enabled: !!orgId,
  });

  if (detail.isPending) return <LoadingState label="Loading license…" rows={4} />;
  if (detail.isError)
    return <ErrorState error={detail.error} onRetry={() => void detail.refetch()} />;
  const lic = detail.data;
  const names = new Map<string, string>([
    ...lic.limits.map((l) => [l.key, l.name] as [string, string]),
    ...lic.modules.map((m) => [m.key, m.name] as [string, string]),
  ]);
  const grace = remaining(lic.plan?.grace_ends_at ?? null, now);

  return (
    <div className="space-y-6">
      <PageHeader
        title="License"
        description={`${lic.plan?.plan_name ?? "No plan"} · issued ${formatDateTime(lic.issued_at)}`}
        actions={
          <Link to="/licenses" className="text-sm underline-offset-2 hover:underline">
            All licenses
          </Link>
        }
      />

      <Summary lic={lic} grace={grace} />

      <section aria-labelledby="usage-h" className="space-y-4">
        <h2 id="usage-h" className="text-base font-semibold">
          Plan limits and live usage
        </h2>
        {usage.isPending ? (
          <LoadingState label="Reading usage from the institution…" rows={2} />
        ) : usage.isError ? (
          <ErrorState error={usage.error} onRetry={() => void usage.refetch()} />
        ) : !usage.data.available ? (
          <Alert>
            Live usage is unavailable right now (the institution app could not be reached). The
            limits below are still the effective limits.
          </Alert>
        ) : (
          <UsageOverview usage={usage.data} onOverride={canManage ? setPreset : undefined} />
        )}
      </section>

      <section aria-labelledby="modules-h" className="space-y-3">
        <h2 id="modules-h" className="text-base font-semibold">
          Modules
        </h2>
        <ModulesCard lic={lic} />
      </section>

      <section aria-labelledby="controls-h" className="space-y-3">
        <h2 id="controls-h" className="text-base font-semibold">
          Lifecycle and enterprise controls
        </h2>
        <Controls
          lic={lic}
          orgId={orgId}
          canManage={canManage}
          canExport={canExport}
          names={names}
          preset={preset}
          onPresetUsed={() => setPreset(null)}
        />
      </section>

      <section aria-labelledby="history-h" className="space-y-3">
        <div className="flex items-center justify-between gap-2">
          <h2 id="history-h" className="text-base font-semibold">
            License history
          </h2>
          <HistoryExport orgId={orgId} />
        </div>
        {events.isPending ? (
          <LoadingState label="Loading history…" rows={3} />
        ) : events.isError ? (
          <ErrorState error={events.error} onRetry={() => void events.refetch()} />
        ) : events.data.length === 0 ? (
          <EmptyState title="No history yet" />
        ) : (
          <Card>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>When</TableHead>
                  <TableHead>Event</TableHead>
                  <TableHead>Plan</TableHead>
                  <TableHead>By</TableHead>
                  <TableHead>Reason</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {events.data.map((e) => (
                  <TableRow key={e.id}>
                    <TableCell>{formatDateTime(e.created_at)}</TableCell>
                    <TableCell>{EVENT_LABEL[e.event_type] ?? e.event_type}</TableCell>
                    <TableCell>
                      {e.from_plan_code && e.to_plan_code
                        ? `${e.from_plan_code} → ${e.to_plan_code}`
                        : (e.to_plan_code ?? e.from_plan_code ?? "—")}
                    </TableCell>
                    <TableCell>{e.system ? "System" : "Super Admin"}</TableCell>
                    <TableCell className="max-w-xs truncate" title={e.reason ?? undefined}>
                      {e.reason ?? "—"}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </Card>
        )}
      </section>
    </div>
  );
}

// ------------------------------------------------------------------------------------ summary
function Summary({ lic, grace }: { lic: LicenseDetail; grace: string | null }) {
  const notify = useNotify();
  const [reveal, setReveal] = useState(false);
  const masked = lic.license_key.replace(/^(AGNO-[A-Z0-9]+)-[A-Z0-9]{4}-/, "$1-••••-");
  async function copy() {
    try {
      await navigator.clipboard.writeText(lic.license_key);
      notify({ title: "License key copied" });
    } catch {
      notify({
        title: "Could not copy",
        description: "Select the key and copy it.",
        tone: "error",
      });
    }
  }
  return (
    <Card className="space-y-4 p-4">
      <div className="flex flex-wrap items-center gap-3">
        <KeyRound className="size-5 text-muted-foreground" aria-hidden="true" />
        <code className="rounded bg-muted px-2 py-1 text-sm" data-testid="license-key">
          {reveal ? lic.license_key : masked}
        </code>
        <Button size="sm" variant="outline" onClick={() => setReveal((v) => !v)}>
          {reveal ? "Hide key" : "Show key"}
        </Button>
        <Button size="sm" variant="outline" onClick={() => void copy()}>
          Copy
        </Button>
        <Badge tone={STATUS_TONE[lic.status]}>{STATUS_LABEL[lic.status]}</Badge>
      </div>
      <p className="text-sm text-muted-foreground">{STATUS_HELP[lic.status]}</p>
      <dl className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Item label="Purchased plan" value={lic.plan?.plan_name ?? "—"} />
        <Item
          label="Expiry date"
          value={lic.plan?.term_end ? formatDateTime(lic.plan.term_end) : "No end date"}
        />
        <Item
          label="Grace period"
          value={
            lic.plan?.grace_ends_at
              ? `Ends ${formatDateTime(lic.plan.grace_ends_at)}${
                  lic.status === "in_grace" && grace ? ` (${grace})` : ""
                }`
              : "—"
          }
        />
        <Item label="Domain binding" value={lic.domain_binding ?? "Not bound"} />
      </dl>
      {lic.license_status === "suspended" ? (
        <Alert>
          Suspended {formatDateTime(lic.suspended_at)}
          {lic.suspend_reason ? `: ${lic.suspend_reason}` : ""}
        </Alert>
      ) : null}
    </Card>
  );
}

function Item({ label, value }: { label: string; value: ReactNode }) {
  return (
    <div>
      <dt className="text-xs uppercase tracking-wide text-muted-foreground">{label}</dt>
      <dd className="mt-0.5 text-sm font-medium">{value}</dd>
    </div>
  );
}

// ------------------------------------------------------------------------------------ controls
type Dialogs = "suspend" | "reactivate" | "regenerate" | "override" | "domain" | "export" | null;

function Controls({
  lic,
  orgId,
  canManage,
  canExport,
  names,
  preset,
  onPresetUsed,
}: {
  lic: LicenseDetail;
  orgId: string;
  canManage: boolean;
  canExport: boolean;
  names: Map<string, string>;
  preset: string | null;
  onPresetUsed: () => void;
}) {
  const notify = useNotify();
  const queryClient = useQueryClient();
  const [open, setOpen] = useState<Dialogs>(null);
  const [presetKey, setPresetKey] = useState<string | undefined>(undefined);
  // "+ Override" on a usage card opens the dialog with that limit already chosen.
  useEffect(() => {
    if (preset) {
      setPresetKey(preset);
      setOpen("override");
      onPresetUsed();
    }
  }, [preset, onPresetUsed]);
  const done = (title: string, next: LicenseDetail) => {
    queryClient.setQueryData([...LICENSES_KEY, orgId], next);
    void queryClient.invalidateQueries({ queryKey: [...LICENSES_KEY, orgId] });
    void queryClient.invalidateQueries({ queryKey: [...LICENSES_KEY, "list"] });
    notify({
      title,
      description:
        next.entitlements_pushed === false
          ? "Saved, but the institution app could not be reached yet. It will catch up on the next sync."
          : undefined,
      tone: next.entitlements_pushed === false ? "info" : "success",
    });
  };
  const reapply = useMutation({
    mutationFn: (id: string) => reapplyLicenseOverride(orgId, id),
    onSuccess: (next) => done("Override re-applied", next),
    onError: (err) =>
      notify({
        title: "Could not re-apply",
        description: describeError(err, ERRORS),
        tone: "error",
      }),
  });
  const revoke = useMutation({
    mutationFn: (id: string) => revokeLicenseOverride(orgId, id),
    onSuccess: (next) => done("Override revoked", next),
    onError: (err) =>
      notify({ title: "Could not revoke", description: describeError(err, ERRORS), tone: "error" }),
  });

  return (
    <div className="grid gap-4 lg:grid-cols-2">
      <Card className="space-y-3 p-4">
        <h3 className="text-sm font-semibold">License status</h3>
        <p className="text-sm text-muted-foreground">
          Suspending makes the institution app read-only for staff (they can still sign in and view
          everything). Students keep viewing and learning.
        </p>
        <div className="flex flex-wrap gap-2">
          {lic.license_status === "active" ? (
            <Button variant="destructive" disabled={!canManage} onClick={() => setOpen("suspend")}>
              <ShieldAlert className="mr-2 size-4" aria-hidden="true" />
              Suspend license
            </Button>
          ) : (
            <Button disabled={!canManage} onClick={() => setOpen("reactivate")}>
              <ShieldCheck className="mr-2 size-4" aria-hidden="true" />
              Reactivate license
            </Button>
          )}
          <Button variant="outline" disabled={!canManage} onClick={() => setOpen("regenerate")}>
            Regenerate key
          </Button>
        </div>
      </Card>

      <Card className="space-y-3 p-4">
        <h3 className="text-sm font-semibold">Domain binding and signed export</h3>
        <p className="text-sm text-muted-foreground">
          Bind the license to a host name and download a signed license file (EdDSA token) for
          self-hosted verification.
        </p>
        <div className="flex flex-wrap gap-2">
          <Button variant="outline" disabled={!canManage} onClick={() => setOpen("domain")}>
            {lic.domain_binding ? "Change domain" : "Bind domain"}
          </Button>
          <Button variant="outline" disabled={!canExport} onClick={() => setOpen("export")}>
            <Download className="mr-2 size-4" aria-hidden="true" />
            Export signed license
          </Button>
        </div>
      </Card>

      <Card className="space-y-3 p-4 lg:col-span-2">
        <div className="flex items-center justify-between gap-2">
          <h3 className="text-sm font-semibold">Overrides</h3>
          <Button
            size="sm"
            disabled={!canManage}
            onClick={() => {
              setPresetKey(undefined);
              setOpen("override");
            }}
          >
            Add override
          </Button>
        </div>
        <p className="text-sm text-muted-foreground">
          Raise one limit or enable one add-on module for this license without changing its plan.
        </p>
        {lic.overrides.length === 0 ? (
          <p className="text-sm">No overrides.</p>
        ) : (
          <ul className="divide-y divide-border">
            {lic.overrides.map((o) => (
              <li
                key={o.id}
                className="flex flex-wrap items-center justify-between gap-2 py-2 text-sm"
              >
                <div>
                  <p className="flex flex-wrap items-center gap-2 font-medium">
                    {describeOverride(o, names)}
                    {overrideChip(o) ? (
                      <span
                        className={`rounded-full px-2 py-0.5 text-xs font-medium ${overrideChip(o)?.tone}`}
                      >
                        {overrideChip(o)?.label}
                      </span>
                    ) : null}
                  </p>
                  <p className="text-xs text-muted-foreground">
                    {o.reason}
                    {o.expires_at ? ` | until ${formatDateTime(o.expires_at)}` : ""}
                  </p>
                  {o.invoice ? (
                    <p className="text-xs text-muted-foreground" data-testid="override-invoice">
                      Invoice {o.invoice.number ?? "(draft)"} |{" "}
                      {money(o.invoice.total_minor, o.invoice.currency)}
                      {" | "}
                      {o.invoice.status}
                      {o.invoice.due_at ? ` | due ${formatDateTime(o.invoice.due_at)}` : ""}
                      {o.activation_mode === "hold_until_paid" ? " | starts when paid" : ""}
                    </p>
                  ) : null}
                </div>
                {o.status === "revoked" ? (
                  <Button
                    size="sm"
                    variant="outline"
                    disabled={!canManage || reapply.isPending || o.invoice?.status !== "paid"}
                    title={
                      o.invoice?.status === "paid"
                        ? "The invoice is paid: bring the override back"
                        : "Record the payment first, then re-apply"
                    }
                    onClick={() => reapply.mutate(o.id)}
                  >
                    Re-apply
                  </Button>
                ) : (
                  <Button
                    size="sm"
                    variant="outline"
                    disabled={!canManage || revoke.isPending}
                    onClick={() => revoke.mutate(o.id)}
                  >
                    Revoke
                  </Button>
                )}
              </li>
            ))}
          </ul>
        )}
      </Card>

      {open === "suspend" || open === "reactivate" ? (
        <ReasonDialog
          title={open === "suspend" ? "Suspend this license?" : "Reactivate this license?"}
          description={
            open === "suspend"
              ? "Staff on the institution app become read-only until you reactivate. Students are not affected."
              : "Staff can create, change and delete again right away."
          }
          confirmLabel={open === "suspend" ? "Suspend" : "Reactivate"}
          destructive={open === "suspend"}
          onClose={() => setOpen(null)}
          onSubmit={async (reason) => {
            const next =
              open === "suspend"
                ? await suspendLicense(orgId, reason)
                : await reactivateLicense(orgId, reason);
            done(open === "suspend" ? "License suspended" : "License reactivated", next);
          }}
        />
      ) : null}
      {open === "regenerate" ? (
        <ReasonDialog
          title="Regenerate the license key?"
          description="Only do this if the key is compromised. The old key stops being valid and every signed license file exported before now will no longer verify."
          confirmLabel="Regenerate key"
          destructive
          requireTick="I understand the old key and exported license files will stop working."
          onClose={() => setOpen(null)}
          onSubmit={async (reason) => {
            done("Key regenerated", await regenerateLicenseKey(orgId, reason));
          }}
        />
      ) : null}
      {open === "override" ? (
        <OverrideDialog
          initialKey={presetKey}
          lic={lic}
          orgId={orgId}
          onClose={() => setOpen(null)}
          onSubmit={async (input, key) =>
            done(
              input.amount_minor ? "Override saved and invoice issued" : "Override saved",
              await addLicenseOverride(orgId, input, key),
            )
          }
        />
      ) : null}
      {open === "domain" ? (
        <DomainDialog
          current={lic.domain_binding}
          onClose={() => setOpen(null)}
          onSubmit={async (domain) => done("Domain saved", await setLicenseDomain(orgId, domain))}
        />
      ) : null}
      {open === "export" ? <ExportDialog orgId={orgId} onClose={() => setOpen(null)} /> : null}
    </div>
  );
}

function ReasonDialog({
  title,
  description,
  confirmLabel,
  destructive,
  requireTick,
  onClose,
  onSubmit,
}: {
  title: string;
  description: string;
  confirmLabel: string;
  destructive?: boolean;
  requireTick?: string;
  onClose: () => void;
  onSubmit: (reason: string) => Promise<void>;
}) {
  const [reason, setReason] = useState("");
  const [ticked, setTicked] = useState(!requireTick);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  async function submit() {
    if (reason.trim().length < 5) {
      setError("Give a reason of at least 5 characters. It goes into the license history.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await onSubmit(reason.trim());
      onClose();
    } catch (err) {
      setError(describeError(err, ERRORS) || "Could not save that.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <Dialog open onOpenChange={(o) => (!o ? onClose() : undefined)}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{title}</DialogTitle>
          <DialogDescription>{description}</DialogDescription>
        </DialogHeader>
        <Label htmlFor="license-reason">Reason</Label>
        <Textarea
          id="license-reason"
          value={reason}
          maxLength={500}
          onChange={(e) => setReason(e.target.value)}
        />
        {requireTick ? (
          <label className="flex items-start gap-2 text-sm">
            <input
              type="checkbox"
              className="mt-1"
              checked={ticked}
              onChange={(e) => setTicked(e.target.checked)}
            />
            <span>{requireTick}</span>
          </label>
        ) : null}
        {error ? <Alert role="alert">{error}</Alert> : null}
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>
            Cancel
          </Button>
          <Button
            variant={destructive ? "destructive" : "default"}
            disabled={busy || !ticked}
            onClick={() => void submit()}
          >
            {confirmLabel}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

function DomainDialog({
  current,
  onClose,
  onSubmit,
}: {
  current: string | null;
  onClose: () => void;
  onSubmit: (domain: string | null) => Promise<void>;
}) {
  const [domain, setDomain] = useState(current ?? "");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  async function submit() {
    setBusy(true);
    setError(null);
    try {
      await onSubmit(domain.trim() || null);
      onClose();
    } catch (err) {
      setError(describeError(err, ERRORS) || "Could not save that.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <Dialog open onOpenChange={(o) => (!o ? onClose() : undefined)}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Domain binding</DialogTitle>
          <DialogDescription>
            Optional. The signed license file names this host and a self-hosted install refuses it
            anywhere else. Leave empty to remove the binding.
          </DialogDescription>
        </DialogHeader>
        <Label htmlFor="license-domain">Host name</Label>
        <Input
          id="license-domain"
          placeholder="lms.example.edu"
          value={domain}
          onChange={(e) => setDomain(e.target.value)}
        />
        {error ? <Alert role="alert">{error}</Alert> : null}
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>
            Cancel
          </Button>
          <Button disabled={busy} onClick={() => void submit()}>
            Save
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

function ExportDialog({ orgId, onClose }: { orgId: string; onClose: () => void }) {
  const notify = useNotify();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  async function download(kind: "lic" | "key") {
    setBusy(true);
    setError(null);
    try {
      if (kind === "lic") {
        const result = await exportLicense(orgId);
        save(new Blob([result.token], { type: "application/jwt" }), "agnohire.lic");
        notify({ title: "Signed license exported", description: "Keep the file safe." });
      } else {
        const result = await getLicensePublicKey();
        save(
          new Blob([result.public_key_pem], { type: "text/plain" }),
          "agnohire-license-public-key.pem",
        );
      }
    } catch (err) {
      setError(describeError(err, ERRORS) || "The export failed.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <Dialog open onOpenChange={(o) => (!o ? onClose() : undefined)}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Signed license export</DialogTitle>
          <DialogDescription>
            A license file (JWT, EdDSA) with the key, plan, effective limits, modules, validity and
            domain. A self-hosted install verifies it with the public key. Each export is recorded
            in the history.
          </DialogDescription>
        </DialogHeader>
        {error ? <Alert role="alert">{error}</Alert> : null}
        <DialogFooter>
          <Button variant="outline" disabled={busy} onClick={() => void download("key")}>
            Download public key
          </Button>
          <Button disabled={busy} onClick={() => void download("lic")}>
            Download license (.lic)
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

function save(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

function HistoryExport({ orgId }: { orgId: string }) {
  const notify = useNotify();
  const [busy, setBusy] = useState(false);
  return (
    <Button
      size="sm"
      variant="outline"
      disabled={busy}
      onClick={async () => {
        setBusy(true);
        try {
          save(await downloadLicenseEventsCsv(orgId), "license-history.csv");
        } catch {
          notify({
            title: "The export failed",
            description: "Try again in a moment.",
            tone: "error",
          });
        } finally {
          setBusy(false);
        }
      }}
    >
      Export CSV
    </Button>
  );
}
