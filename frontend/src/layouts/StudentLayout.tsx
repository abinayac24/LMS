import { ChevronDown, KeyRound, LogOut, Menu, X } from "lucide-react";
import * as React from "react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel, DropdownMenuSeparator, DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { NotificationBell } from "@/features/notifications/NotificationBell";
import { levelForPath } from "@/lib/planAccess";
import { studentNav, studentNavGroups } from "@/navigation/nav";
import { cn, initials } from "@/lib/utils";
import { useAuth } from "@/stores/authStore";

const COLLAPSE_KEY = "student.sidebar.collapsed";

function readCollapsed(): boolean {
  try { return localStorage.getItem(COLLAPSE_KEY) === "1"; } catch { return false; }
}

const itemMatches = (to: string, end: boolean | undefined, pathname: string) =>
  end ? pathname === to : pathname === to || pathname.startsWith(`${to}/`);

// Same link styling as the staff sidebar so both portals share one type scale.
const linkClass = (isActive: boolean, collapsed: boolean) =>
  cn(
    "flex items-center rounded-md py-2 text-sm font-medium transition-colors",
    collapsed ? "justify-center px-0" : "gap-3 px-3",
    isActive ? "bg-accent text-accent-foreground" : "text-muted-foreground hover:bg-secondary hover:text-foreground",
  );

function Chevron({ open }: { open: boolean }) {
  return <ChevronDown className={cn("ml-auto size-4 shrink-0 transition-transform duration-150", !open && "-rotate-90")} aria-hidden />;
}

/** Grouped student navigation; each group is a dropdown (like the staff sidebar). `collapsed` = icons only. */
function Sidebar({ collapsed = false, onNavigate }: { collapsed?: boolean; onNavigate?: () => void }) {
  const { pathname } = useLocation();
  // Groups the user toggled; anything else is open when it holds the active page (or by default).
  const [toggled, setToggled] = React.useState<Record<string, boolean>>({});
  const isOpen = (label: string) => toggled[label] ?? true;
  const featureAccess = useAuth((s) => s.session?.entitlements?.featureAccess);
  const toggle = (label: string) => setToggled((t) => ({ ...t, [label]: !(t[label] ?? true) }));

  return (
    <nav aria-label="Student navigation" className={cn("flex min-h-0 flex-1 flex-col gap-4 overflow-y-auto overflow-x-hidden py-4", collapsed ? "px-2" : "px-3")}>
      {studentNavGroups.map((raw, i) => {
        const g = { ...raw, items: raw.items.filter((it) => levelForPath(featureAccess, it.to) !== "hidden") };
        if (g.items.length === 0) return null;
        const active = g.items.some((it) => itemMatches(it.to, it.end, pathname));
        const open = collapsed || isOpen(g.label) || active;
        return (
          <div key={g.label} className="space-y-1">
            {!collapsed && (
              <button
                type="button"
                onClick={() => toggle(g.label)}
                aria-expanded={open}
                className={cn(
                  "flex w-full items-center rounded-md px-3 py-1 text-xs font-semibold uppercase tracking-wider hover:text-foreground",
                  active ? "text-accent-foreground" : "text-muted-foreground",
                )}
              >
                {g.label}
                <Chevron open={open} />
              </button>
            )}
            {collapsed && i > 0 && <div className="mx-2 border-t border-border" aria-hidden />}
            {open &&
              g.items.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.end}
                  onClick={onNavigate}
                  title={collapsed ? item.label : undefined}
                  aria-label={collapsed ? item.label : undefined}
                  className={({ isActive }) => linkClass(isActive, collapsed)}
                >
                  <item.icon className="size-4 shrink-0" aria-hidden />
                  {!collapsed && (
                    <>
                      <span className="min-w-0 flex-1 truncate">{item.label}</span>
                      {item.soon && <span className="rounded bg-muted px-1.5 py-0.5 text-[10px] font-medium text-muted-foreground">Soon</span>}
                    </>
                  )}
                </NavLink>
              ))}
          </div>
        );
      })}
    </nav>
  );
}

/** Best-matching nav label for the header's page context. */
function pageLabel(pathname: string): string {
  if (pathname.startsWith("/student/notifications")) return "Notifications";
  const match = [...studentNav]
    .filter((i) => (i.end ? pathname === i.to : pathname === i.to || pathname.startsWith(`${i.to}/`)))
    .sort((a, b) => b.to.length - a.to.length)[0];
  return match?.label ?? "";
}

/** Student workspace: collapsible grouped sidebar (slide-out drawer below lg) + compact header. */
export function StudentLayout() {
  const session = useAuth((s) => s.session)!;
  const logout = useAuth((s) => s.logout);
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const [open, setOpen] = React.useState(false);
  React.useEffect(() => setOpen(false), [pathname]);
  React.useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);

  const [collapsed, setCollapsed] = React.useState(readCollapsed);
  const toggleCollapsed = () =>
    setCollapsed((c) => {
      try { localStorage.setItem(COLLAPSE_KEY, c ? "0" : "1"); } catch { /* storage unavailable */ }
      return !c;
    });

  const brand = (compact: boolean) => (
    <div className={cn("flex h-14 shrink-0 items-center border-b border-border", compact ? "justify-center px-2" : "gap-2.5 px-4")} title={compact ? session.tenant.name : undefined}>
      <span className="flex size-8 shrink-0 items-center justify-center rounded-md bg-primary text-sm font-bold text-primary-foreground" aria-hidden>
        {initials(session.tenant.name) || "A"}
      </span>
      {!compact && (
        <div className="min-w-0">
          <p className="truncate text-sm font-semibold leading-tight">{session.tenant.name}</p>
          <p className="text-xs text-muted-foreground">Student Portal</p>
        </div>
      )}
    </div>
  );
  const label = pageLabel(pathname);

  return (
    <div className={cn("min-h-screen bg-background lg:grid lg:transition-[grid-template-columns] lg:duration-200 lg:ease-out", collapsed ? "lg:grid-cols-[4.25rem_minmax(0,1fr)]" : "lg:grid-cols-[15rem_minmax(0,1fr)]")}>
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:rounded-md focus:bg-card focus:px-3 focus:py-2">
        Skip to content
      </a>

      <aside className="sticky top-0 hidden h-screen min-h-0 flex-col overflow-hidden border-r border-border bg-sidebar lg:flex">
        {brand(collapsed)}
        <Sidebar collapsed={collapsed} />
      </aside>

      {open && (
        <div className="fixed inset-0 z-40 lg:hidden" role="dialog" aria-modal="true" aria-label="Navigation">
          <button className="absolute inset-0 bg-foreground/40" aria-label="Close navigation" onClick={() => setOpen(false)} />
          <aside className="absolute inset-y-0 left-0 flex w-72 max-w-[85%] flex-col bg-sidebar shadow-lg">
            <div className="flex items-center justify-between pr-2">
              <div className="flex-1">{brand(false)}</div>
              <Button variant="ghost" size="icon" onClick={() => setOpen(false)} aria-label="Close menu"><X /></Button>
            </div>
            <Sidebar onNavigate={() => setOpen(false)} />
          </aside>
        </div>
      )}

      <div className="flex min-w-0 flex-col">
        <header className="sticky top-0 z-30 flex h-14 items-center justify-between gap-3 border-b border-border bg-card/95 px-4 backdrop-blur sm:px-6">
          <div className="flex min-w-0 items-center gap-1.5">
            <Button
              variant="ghost" size="icon" className="lg:hidden" onClick={() => setOpen(true)}
              aria-label="Open menu"
            ><Menu /></Button>
            <Button
              variant="ghost" size="icon" className="hidden lg:inline-flex" onClick={toggleCollapsed}
              aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"} title={collapsed ? "Expand sidebar" : "Collapse sidebar"} aria-expanded={!collapsed}
            ><Menu /></Button>
            <div className="ml-1 flex min-w-0 items-center gap-2 text-sm">
              <span className="hidden truncate text-muted-foreground sm:inline">{session.tenant.name}</span>
              {label && <span className="hidden text-muted-foreground/60 sm:inline" aria-hidden>/</span>}
              <span className="truncate font-semibold">{label || "Student Portal"}</span>
            </div>
          </div>
          <div className="flex items-center gap-1">
            <NotificationBell />
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="ghost" className="gap-2 px-2" aria-label="Account menu">
                  <span className="flex size-7 items-center justify-center rounded-full bg-accent text-xs font-semibold text-accent-foreground">{initials(session.user.fullName)}</span>
                  <span className="hidden max-w-40 truncate text-sm font-medium md:inline">{session.user.fullName}</span>
                  <ChevronDown className="hidden size-3.5 text-muted-foreground md:block" aria-hidden />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="w-60">
                <DropdownMenuLabel>
                  <span className="block text-sm font-medium text-foreground">{session.user.fullName}</span>
                  <span className="block truncate font-normal">{session.user.email}</span>
                </DropdownMenuLabel>
                <DropdownMenuSeparator />
                <DropdownMenuItem onSelect={() => navigate("/student/profile")}>My profile</DropdownMenuItem>
                <DropdownMenuItem onSelect={() => navigate("/change-password")}><KeyRound /> Change password</DropdownMenuItem>
                <DropdownMenuItem onSelect={async () => { await logout(); navigate("/login"); }}><LogOut /> Sign out</DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        </header>
        <main id="main" className="w-full min-w-0 flex-1 px-4 py-5 sm:px-6 lg:px-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
