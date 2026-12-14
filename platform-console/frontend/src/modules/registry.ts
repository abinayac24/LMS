// The Super Admin modules shown in the sidebar. The sidebar and the routes are built from this list,
// so a module is added in ONE place. Only modules that exist are listed: there are no "Soon" entries.
//
// `anyOf`: a module is shown (and its pages open) only if the user holds at least one of these
// permission codes. The server enforces every one of them again on each request.
import {
  Bell,
  Building,
  BadgeCheck,
  BarChart3,
  CreditCard,
  KeyRound,
  LayoutDashboard,
  type LucideIcon,
  ShieldCheck,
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
  summary: string;
  // Sub-pages shown under the module in the sidebar.
  links?: readonly ModuleLink[];
}

export const MODULES: readonly ModuleDefinition[] = [
  {
    number: 1,
    id: "dashboard",
    title: "Dashboard",
    path: "/dashboard",
    icon: LayoutDashboard,
    anyOf: ["dashboard.view"],
    summary: "Platform-level counts and service health.",
  },
  {
    number: 2,
    id: "organizations",
    title: "Organization Management",
    path: "/organizations",
    icon: Building,
    anyOf: ["organization.view_all"],
    summary: "Create and manage customer organizations.",
  },
  {
    number: 3,
    id: "plans",
    title: "Plans and Billing",
    path: "/plans",
    icon: CreditCard,
    anyOf: ["plan.view", "subscription.view"],
    summary:
      "Plans, what they include, their limits, and institutions' requests to renew or change.",
    links: [
      { path: "/plans", label: "Plans", anyOf: ["plan.view"] },
      { path: "/plan-requests", label: "Plan requests", anyOf: ["subscription.view"] },
      { path: "/invoices", label: "Invoices", anyOf: ["subscription.view"] },
      { path: "/reconciliation", label: "Reconciliation", anyOf: ["subscription.view"] },
      { path: "/billing-settings", label: "Billing settings", anyOf: ["subscription.view"] },
    ],
  },
  {
    number: 4,
    id: "licenses",
    title: "License Management",
    path: "/licenses",
    icon: BadgeCheck,
    anyOf: ["license.view"],
    summary:
      "License Keys, plan limits against live usage, suspension, overrides and signed license files.",
  },
  {
    number: 5,
    id: "analytics",
    title: "Usage & Analytics",
    path: "/analytics",
    icon: BarChart3,
    anyOf: ["analytics.view"],
    summary:
      "Adoption, capacity and revenue across all organizations, and one organization's usage.",
  },
  {
    number: 6,
    id: "platform-users",
    title: "Platform User Management",
    path: "/platform-users",
    icon: UsersRound,
    anyOf: ["user.view_all", "invitation.view_all"],
    summary: "Platform staff accounts, invitations, sessions and role assignments.",
    links: [
      { path: "/platform-users", label: "Users", anyOf: ["user.view_all"] },
      { path: "/platform-users/invitations", label: "Invitations", anyOf: ["invitation.view_all"] },
    ],
  },
  {
    number: 7,
    id: "roles",
    title: "Roles and Permissions",
    path: "/roles",
    icon: KeyRound,
    anyOf: ["role.view_all", "audit_event.view_all"],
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
    number: 8,
    id: "notifications",
    title: "Notification Management",
    path: "/notifications",
    icon: Bell,
    anyOf: ["notification.view_settings"],
    summary: "Email delivery settings. Templates and delivery logs come later.",
  },
  {
    number: 9,
    id: "audit",
    title: "Audit Management",
    path: "/audit",
    icon: ShieldCheck,
    anyOf: ["audit_event.view_all"],
    summary: "Who did what, and when, across the console.",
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
