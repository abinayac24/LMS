// "Modules in this license": one tile per module, each marked Included (in the plan), Override (added
// on top of the plan by a license override, shown in blue) or Locked (not available). Tokens only.
import {
  Building2,
  Check,
  ClipboardCheck,
  FileInput,
  GraduationCap,
  Landmark,
  Lock,
  Mail,
  Network,
  PlayCircle,
  ShieldCheck,
  Sparkles,
  Users,
  ArrowLeftRight,
  Boxes,
  type LucideIcon,
} from "lucide-react";

import type { LicenseDetail } from "@/api/platform";
import { Card } from "@/components/ui/primitives";

// Looked up by the module key, then by words in its name, so a new module still gets an icon.
const BY_WORD: [RegExp, LucideIcon][] = [
  [/core|institution/i, Landmark],
  [/academic|structure/i, Network],
  [/people/i, Users],
  [/bulk|import|export/i, ArrowLeftRight],
  [/role/i, ShieldCheck],
  [/course|learning/i, GraduationCap],
  [/media/i, PlayCircle],
  [/student|portal/i, Building2],
  [/email|mail/i, Mail],
  [/audit/i, ClipboardCheck],
  [/placement/i, FileInput],
];
function iconFor(key: string, name: string): LucideIcon {
  for (const [re, icon] of BY_WORD) if (re.test(key) || re.test(name)) return icon;
  return Boxes;
}

type Kind = "included" | "override" | "locked";

const TILE: Record<Kind, string> = {
  included: "border-border bg-card",
  override: "border-info/40 bg-info/10",
  locked: "border-border bg-muted/40",
};
const PILL: Record<Kind, string> = {
  included: "bg-success/15 text-success",
  override: "bg-info/15 text-info",
  locked: "bg-muted text-muted-foreground",
};
const ICON_CLASS: Record<Kind, string> = {
  included: "text-muted-foreground",
  override: "text-info",
  locked: "text-muted-foreground/60",
};

function Pill({ kind, awaiting }: { kind: Kind; awaiting?: boolean }) {
  const Glyph = kind === "included" ? Check : kind === "override" ? Sparkles : Lock;
  const label = awaiting
    ? "Awaiting payment"
    : kind === "included"
      ? "Included"
      : kind === "override"
        ? "Override"
        : "Locked";
  return (
    <span
      className={`inline-flex shrink-0 items-center gap-1 rounded-full px-2.5 py-1 text-xs font-medium ${PILL[kind]}`}
    >
      <Glyph className="size-3.5" aria-hidden="true" />
      {label}
    </span>
  );
}

function Chip({ dot, children }: { dot: string; children: string }) {
  return (
    <span className="inline-flex items-center gap-1.5 rounded-full bg-muted px-3 py-1 text-sm font-medium">
      <span className={`inline-block size-2 rounded-full ${dot}`} aria-hidden="true" />
      {children}
    </span>
  );
}

export function ModulesCard({ lic }: { lic: LicenseDetail }) {
  const modules = lic.modules.filter((m) => !m.coming_soon);
  const kindOf = (m: (typeof modules)[number]): Kind =>
    !m.included ? "locked" : m.by_override ? "override" : "included";
  const included = modules.filter((m) => kindOf(m) === "included").length;
  const overrides = modules.filter((m) => kindOf(m) === "override").length;
  const locked = modules.filter((m) => kindOf(m) === "locked").length;
  const active = included + overrides;
  // An add-on that has been invoiced but not paid yet is not active; say why it is still locked.
  const awaitingKeys = new Set(
    lic.overrides
      .filter((o) => o.kind === "feature" && o.status === "awaiting_payment")
      .map((o) => o.key),
  );

  return (
    <Card className="space-y-5 p-5" data-testid="license-modules">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h3 className="text-lg font-semibold">Modules in this license</h3>
        <div className="flex flex-wrap items-center gap-2">
          <Chip dot="bg-success">{`${included} Included in Plan`}</Chip>
          <Chip dot="bg-info">{`${overrides} Add-on Overrides`}</Chip>
          <Chip dot="bg-muted-foreground/60">{`${locked} Locked`}</Chip>
          <span className="inline-flex items-center rounded-full border border-border px-3 py-1 text-sm font-medium">
            {`${active} of ${modules.length} Active`}
          </span>
        </div>
      </div>

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {modules.map((m) => {
          const kind = kindOf(m);
          const Icon = iconFor(m.key, m.name);
          return (
            <div
              key={m.key}
              className={`flex items-center justify-between gap-3 rounded-lg border p-3.5 ${TILE[kind]}`}
              data-testid={`module-${m.key}`}
              data-kind={kind}
            >
              <div className="flex min-w-0 items-center gap-3">
                <Icon className={`size-6 shrink-0 ${ICON_CLASS[kind]}`} aria-hidden="true" />
                <span className="truncate text-sm font-semibold">{m.name}</span>
              </div>
              <Pill kind={kind} awaiting={kind === "locked" && awaitingKeys.has(m.key)} />
            </div>
          );
        })}
      </div>

      <p className="text-sm text-muted-foreground">
        Modules update automatically when the plan or overrides change.
      </p>
    </Card>
  );
}
