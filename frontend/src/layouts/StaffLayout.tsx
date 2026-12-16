import { ChevronDown, KeyRound, LogOut, Menu, Moon, Sun } from "lucide-react";
import * as React from "react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog";
import { NotificationBell } from "@/features/notifications/NotificationBell";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel, DropdownMenuSeparator, DropdownMenuTrigger } from "@/components/ui/dropdown-menu";
import { PlanBanner } from "@/features/plan/PlanBanner";
import { levelForPath } from "@/lib/planAccess";
import { filterGroups, isSection, staffNavFor, type NavEntry, type NavItem } from "@/navigation/nav";
import { cn, initials } from "@/lib/utils";
import { useAuth } from "@/stores/authStore";
import { useTheme } from "@/stores/themeStore";

const COLLAPSE_KEY = "lms.sidebar.collapsed";

function readCollapsed(): boolean {
  try { return localStorage.getItem(COLLAPSE_KEY) === "1"; } catch { return false; }
}

function itemMatches(item: NavItem, pathname: string): boolean {
  return item.end ? pathname === item.to : pathname === item.to || pathname.startsWith(item.to + "/");
}
const entryActive = (e: NavEntry, pathname: string): boolean =>
  isSection(e) ? e.items.some((i) => itemMatches(i, pathname)) : itemMatches(e, pathname);

const linkClass = (isActive: boolean, collapsed: boolean, nested = false) =>
  cn(
    "flex items-center rounded-md py-2 text-sm font-medium transition-colors",
    collapsed ? "justify-center px-0" : cn("gap-3 px-3", nested && "pl-9"),
    isActive ? "bg-accent text-accent-foreground" : "text-muted-foreground hover:bg-secondary hover:text-foreground",
  );

function Chevron({ open }: { open: boolean }) {
  return <ChevronDown className={cn("ml-auto size-4 shrink-0 transition-transform duration-150", !open && "-rotate-90")} aria-hidden />;
}

function Sidebar({ onNavigate, collapsed = false }: { onNavigate?: () => void; collapsed?: boolean }) {
  const session = useAuth((s) => s.session)!;
  const can = useAuth((s) => s.can);
  const { pathname } = useLocation();
  const featureAccess = session.entitlements?.featureAccess;
  const groups = filterGroups(staffNavFor(session.roles), can, (to) => levelForPath(featureAccess, to) === "hidden");
  // Keys the user explicitly toggled; anything else follows "contains the active page".
  const [toggled, setToggled] = React.useState<Record<string, boolean>>({});
  const isOpen = (key: string, active: boolean) => toggled[key] ?? active;
  const toggle = (key: string, active: boolean) => setToggled((t) => ({ ...t, [key]: !(t[key] ?? active) }));

  const renderLink = (item: NavItem, nested = false) => (
    <NavLink
      key={item.to}
      to={item.to}
      end={item.end}
      onClick={onNavigate}
      title={collapsed ? item.label : undefined}
      aria-label={collapsed ? item.label : undefined}
      className={({ isActive }) => linkClass(isActive, collapsed, nested)}
    >
      <item.icon className="size-4 shrink-0" aria-hidden />
      {!collapsed && item.label}
    </NavLink>
  );

  return (
    <nav aria-label="Main navigation" className={cn("flex min-h-0 flex-1 flex-col gap-4 overflow-y-auto overflow-x-hidden py-4", collapsed ? "px-2 [scrollbar-width:none] [&::-webkit-scrollbar]:hidden" : "px-3 [scrollbar-width:thin]")}>
      {groups.map((g, i) => {
        const gKey = g.label ?? `g${i}`;
        const gActive = g.items.some((e) => entryActive(e, pathname));
        const gOpen = !g.collapsible || collapsed || isOpen(gKey, true);
        return (
          <div key={gKey} className="space-y-1">
            {g.label && !collapsed && (
              g.collapsible ? (
                <button
                  type="button"
                  onClick={() => toggle(gKey, true)}
                  aria-expanded={gOpen}
                  className={cn(
                    "flex w-full items-center rounded-md px-3 py-1 text-xs font-semibold uppercase tracking-wider hover:text-foreground",
                    gActive ? "text-accent-foreground" : "text-muted-foreground",
                  )}
                >
                  {g.label}
                  <Chevron open={gOpen} />
                </button>
              ) : (
                <p className="px-3 text-xs font-semibold uppercase tracking-wider text-muted-foreground">{g.label}</p>
              )
            )}
            {collapsed && i > 0 && <div className="mx-2 border-t border-border" aria-hidden />}
            {gOpen && g.items.map((e) => {
              if (!isSection(e)) return renderLink(e);
              if (collapsed) return e.items.map((it) => renderLink(it));
              const sKey = `${gKey}/${e.label}`;
              const sActive = entryActive(e, pathname);
              const sOpen = isOpen(sKey, sActive);
              return (
                <div key={sKey} className="space-y-1">
                  <button
                    type="button"
                    onClick={() => toggle(sKey, sActive)}
                    aria-expanded={sOpen}
                    className={cn(
                      "flex w-full items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors",
                      sActive ? "text-accent-foreground" : "text-muted-foreground hover:bg-secondary hover:text-foreground",
                    )}
                  >
                    <e.icon className="size-4 shrink-0" aria-hidden />
                    {e.label}
                    <Chevron open={sOpen} />
                  </button>
                  {sOpen && e.items.map((it) => renderLink(it, true))}
                </div>
              );
            })}
          </div>
        );
      })}
    </nav>
  );
}

export function StaffLayout() {
  const session = useAuth((s) => s.session)!;
  const logout = useAuth((s) => s.logout);
  const navigate = useNavigate();
  const theme = useTheme((s) => s.theme);
  const toggleTheme = useTheme((s) => s.toggle);
  const location = useLocation();
  const [open, setOpen] = React.useState(false);
  React.useEffect(() => setOpen(false), [location.pathname]);

  const [collapsed, setCollapsed] = React.useState(readCollapsed);
  const toggleCollapsed = () =>
    setCollapsed((c) => {
      try { localStorage.setItem(COLLAPSE_KEY, c ? "0" : "1"); } catch { /* storage unavailable */ }
      return !c;
    });

  const toggleButton = (
    <Button
      variant="ghost"
      size="icon"
      className="shrink-0"
      onClick={toggleCollapsed}
      aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
      title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
      aria-expanded={!collapsed}
    >
      <Menu />
    </Button>
  );

  // Same pattern as the Super Admin console: the hamburger lives in the sidebar header and collapses it.
  // `toggle` is true only for the desktop sidebar (the mobile drawer is closed by its own X / Escape).
  const brandFor = (compact: boolean, toggle = false) => (
    <div className={cn("flex h-14 shrink-0 items-center border-b border-border", compact ? "justify-center px-2" : "gap-2.5 px-4")}>
      {compact && toggle ? (
        toggleButton
      ) : (
        <>
          <div className="flex min-w-0 flex-1 items-center gap-2.5" title={compact ? session.tenant.name : undefined}>
            <span className="flex size-8 shrink-0 items-center justify-center rounded-md bg-primary text-sm font-bold text-primary-foreground" aria-hidden>
              {initials(session.tenant.name) || "A"}
            </span>
            {!compact && (
              <div className="min-w-0">
                <p className="truncate text-sm font-semibold leading-tight">{session.tenant.name}</p>
                <p className="text-xs text-muted-foreground">AgnoHire LMS</p>
              </div>
            )}
          </div>
          {toggle && toggleButton}
        </>
      )}
    </div>
  );

  return (
    <div
      className={cn(
        "min-h-screen bg-background lg:grid lg:transition-[grid-template-columns] lg:duration-200 lg:ease-out",
        collapsed ? "lg:grid-cols-[4.25rem_1fr]" : "lg:grid-cols-[16rem_1fr]",
      )}
    >
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:rounded-md focus:bg-card focus:px-3 focus:py-2">
        Skip to content
      </a>
      <aside className="sticky top-0 hidden h-screen min-h-0 flex-col overflow-hidden border-r border-border bg-sidebar lg:flex">
        {brandFor(collapsed, true)}
        <Sidebar collapsed={collapsed} />
      </aside>

      {/* Mobile drawer: Radix Dialog gives the focus trap, Escape, scroll lock and focus return. */}
      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent className="top-0 left-0 flex h-full max-h-full w-72 max-w-[85vw] translate-x-0 translate-y-0 flex-col gap-0 overflow-hidden rounded-none bg-sidebar p-0 lg:hidden">
          <DialogTitle className="sr-only">Navigation</DialogTitle>
          <DialogDescription className="sr-only">Main navigation</DialogDescription>
          {brandFor(false)}
          <Sidebar onNavigate={() => setOpen(false)} />
        </DialogContent>
      </Dialog>

      <div className="flex min-w-0 flex-col">
        <header className="sticky top-0 z-30 flex h-14 items-center justify-between gap-3 border-b border-border bg-card/90 px-4 backdrop-blur sm:px-6">
          <div className="flex items-center gap-2">
            <Button variant="ghost" size="icon" className="lg:hidden" onClick={() => setOpen(true)} aria-label="Open menu"><Menu /></Button>
            <div className="hidden text-sm text-muted-foreground lg:block">{session.roles.map((r) => r.name).filter((n) => n !== "Staff Member").join(" · ") || "Staff"}</div>
          </div>
          <div className="flex items-center gap-1">
          <NotificationBell />
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="ghost" className="gap-2 px-2" aria-label="Account menu">
                <span className="flex size-7 items-center justify-center rounded-full bg-accent text-xs font-semibold text-accent-foreground">{initials(session.user.fullName)}</span>
                <span className="hidden text-sm font-medium sm:inline">{session.user.fullName}</span>
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" className="w-60">
              <DropdownMenuLabel>
                <span className="block text-sm font-medium text-foreground">{session.user.fullName}</span>
                <span className="block font-normal">{session.user.email}</span>
              </DropdownMenuLabel>
              <DropdownMenuSeparator />
              <DropdownMenuItem onSelect={(e) => { e.preventDefault(); toggleTheme(); }}>
                {theme === "dark" ? <Sun /> : <Moon />} {theme === "dark" ? "Light mode" : "Dark mode"}
              </DropdownMenuItem>
              <DropdownMenuItem onSelect={() => navigate("/change-password")}>
                <KeyRound /> Change password
              </DropdownMenuItem>
              <DropdownMenuItem onSelect={async () => { await logout(); navigate("/login"); }}>
                <LogOut /> Sign out
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
          </div>
        </header>
        <PlanBanner />
        <main id="main" className="mx-auto w-full max-w-7xl flex-1 p-4 sm:p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
