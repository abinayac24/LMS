// The 18 Super Admin modules (spec 6.1). The sidebar, the routes and the placeholders are all
// built from this list, so a module is added or finished in ONE place.
//
// `anyOf`: a module is shown (and its pages open) only if the user holds at least one of these
// permission codes. Modules whose phase has not added real codes yet use `dashboard.view`, which
// every seeded system role holds (ADR-0038); there is no backend route behind them to enforce.
import {
  Activity,
  Bell,
  Blocks,
  Building,
  ChartColumn,
  Contact,
  CreditCard,
  Gauge,
  KeyRound,
  LayoutDashboard,
  LifeBuoy,
  type LucideIcon,
  Network,
  Plug,
  School,
  Settings2,
  ShieldCheck,
  Ticket,
  UsersRound,
} from "lucide-react";

export interface ModuleLink {
  path: string;
  label: string;
  anyOf: readonly string[];
}

export interface ModuleDefinition {
  number: number;
  id: string;
  title: string;
  path: string;
  icon: LucideIcon;
  anyOf: readonly string[];
  status: "built" | "placeholder";
  // For placeholders: the phase that delivers it, shown to the user.
  phase?: string;
  summary: string;
  // Sub-pages shown under the module in the sidebar (built modules only).
  links?: readonly ModuleLink[];
}

const LATER = ["dashboard.view"] as const;

export const MODULES: readonly ModuleDefinition[] = [
  {
    number: 1,
    id: "dashboard",
    title: "Dashboard",
    path: "/dashboard",
    icon: LayoutDashboard,
    anyOf: ["dashboard.view"],
    status: "built",
    summary: "Platform-level counts and service health.",
  },
  {
    number: 2,
    id: "organizations",
    title: "Organization Management",
    path: "/organizations",
    icon: Building,
    anyOf: ["organization.view_all"],
    status: "built",
    summary: "Create and manage customer organizations.",
  },
  {
    number: 3,
    id: "workspaces",
    title: "Workspace Management",
    path: "/workspaces",
    icon: Network,
    anyOf: ["workspace.view_all"],
    status: "placeholder",
    phase: "Phase 4",
    summary: "Provision and manage workspaces.",
  },
  {
    number: 4,
    id: "institutions",
    title: "Institution Management",
    path: "/institutions",
    icon: School,
    anyOf: ["institution.view_all"],
    status: "placeholder",
    phase: "Phase 6",
    summary: "Institution profiles inside workspaces.",
  },
  {
    number: 5,
    id: "customers",
    title: "Customer Management",
    path: "/customers",
    icon: Contact,
    anyOf: LATER,
    status: "placeholder",
    phase: "a later phase",
    summary: "Customer accounts and contacts.",
  },
  {
    number: 6,
    id: "products",
    title: "Product and Module Management",
    path: "/products",
    icon: Blocks,
    anyOf: LATER,
    status: "placeholder",
    phase: "a later phase",
    summary: "Products and the modules they include.",
  },
  {
    number: 7,
    id: "licenses",
    title: "License Management",
    path: "/licenses",
    icon: Ticket,
    anyOf: LATER,
    status: "placeholder",
    phase: "a later phase",
    summary: "Licenses and entitlements.",
  },
  {
    number: 8,
    id: "billing",
    title: "Subscription and Billing Management",
    path: "/billing",
    icon: CreditCard,
    anyOf: LATER,
    status: "placeholder",
    phase: "a later phase",
    summary: "Subscriptions, invoices and payments.",
  },
  {
    number: 9,
    id: "usage",
    title: "Usage and Quota Management",
    path: "/usage",
    icon: Gauge,
    anyOf: LATER,
    status: "placeholder",
    phase: "a later phase",
    summary: "Usage metering and quotas.",
  },
  {
    number: 10,
    id: "platform-users",
    title: "Platform User Management",
    path: "/platform-users",
    icon: UsersRound,
    anyOf: ["user.view_all", "invitation.view_all"],
    status: "built",
    summary: "Platform staff accounts, invitations, sessions and role assignments.",
    links: [
      { path: "/platform-users", label: "Users", anyOf: ["user.view_all"] },
      { path: "/platform-users/invitations", label: "Invitations", anyOf: ["invitation.view_all"] },
    ],
  },
  {
    number: 11,
    id: "roles",
    title: "Roles and Permissions",
    path: "/roles",
    icon: KeyRound,
    anyOf: ["role.view_all", "audit_event.view_all"],
    status: "built",
    summary: "Platform roles, the permission catalog and authorization history.",
    links: [
      { path: "/roles", label: "Roles", anyOf: ["role.view_all"] },
      { path: "/permissions", label: "Permission catalog", anyOf: ["role.view_all"] },
      {
        path: "/authorization-history",
        label: "Authorization history",
        anyOf: ["audit_event.view_all"],
      },
    ],
  },
  {
    number: 12,
    id: "tenant-configuration",
    title: "Tenant Configuration",
    path: "/tenant-configuration",
    icon: Settings2,
    anyOf: LATER,
    status: "placeholder",
    phase: "a later phase",
    summary: "Per-tenant settings and defaults.",
  },
  {
    number: 13,
    id: "integrations",
    title: "Integration Management",
    path: "/integrations",
    icon: Plug,
    anyOf: LATER,
    status: "placeholder",
    phase: "a later phase",
    summary: "Third-party integrations.",
  },
  {
    number: 14,
    id: "notifications",
    title: "Notification Management",
    path: "/notifications",
    icon: Bell,
    anyOf: ["notification.view_settings"],
    status: "built",
    summary: "Email delivery settings. Templates and delivery logs come later.",
  },
  {
    number: 15,
    id: "analytics",
    title: "Platform Analytics",
    path: "/analytics",
    icon: ChartColumn,
    anyOf: LATER,
    status: "placeholder",
    phase: "a later phase",
    summary: "Platform-level SaaS analytics.",
  },
  {
    number: 16,
    id: "audit",
    title: "Audit and Security Management",
    path: "/audit",
    icon: ShieldCheck,
    anyOf: ["audit_event.view_all"],
    status: "placeholder",
    phase: "a later phase",
    summary: "Audit log and security settings.",
  },
  {
    number: 17,
    id: "support",
    title: "Support Management",
    path: "/support",
    icon: LifeBuoy,
    anyOf: LATER,
    status: "placeholder",
    phase: "a later phase",
    summary: "Support requests and approved support access.",
  },
  {
    number: 18,
    id: "system",
    title: "System Monitoring and Configuration",
    path: "/system",
    icon: Activity,
    anyOf: LATER,
    status: "placeholder",
    phase: "a later phase",
    summary: "Service monitoring and platform configuration.",
  },
];

export function moduleForPath(pathname: string): ModuleDefinition | undefined {
  // The longest matching module path wins ("/permissions" belongs to Roles via its links).
  for (const module of MODULES) {
    if (pathname === module.path || pathname.startsWith(`${module.path}/`)) {
      return module;
    }
    if (
      module.links?.some((link) => pathname === link.path || pathname.startsWith(`${link.path}/`))
    ) {
      return module;
    }
  }
  return undefined;
}
