import { Building, History, Mail, LayoutDashboard, LogOut, Menu, ShieldAlert, ShieldCheck, X } from "lucide-react";
import * as React from "react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { cn, initials } from "@/lib/utils";
import { usePlatform } from "@/stores/platformStore";

const NAV = [
  { label: "Dashboard", to: "/platform", icon: LayoutDashboard, end: true },
  { label: "Institutions", to: "/platform/institutions", icon: Building },
  { label: "Email settings", to: "/platform/email", icon: Mail },
  { label: "Quarantine", to: "/platform/quarantine", icon: ShieldAlert },
  { label: "Platform audit", to: "/platform/audit", icon: History },
];

function Sidebar({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <nav aria-label="Platform navigation" className="flex h-full flex-col gap-1 overflow-y-auto px-3 py-4">
      <p className="px-3 pb-1 text-xs font-semibold uppercase tracking-wider text-muted-foreground">Platform</p>
      {NAV.map((item) => (
        <NavLink
          key={item.to}
          to={item.to}
          end={item.end}
          onClick={onNavigate}
          className={({ isActive }) =>
            cn(
              "flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors",
              isActive ? "bg-accent text-accent-foreground" : "text-muted-foreground hover:bg-secondary hover:text-foreground",
            )
          }
        >
          <item.icon className="size-4 shrink-0" aria-hidden />
          {item.label}
        </NavLink>
      ))}
    </nav>
  );
}

export function PlatformLayout() {
  const admin = usePlatform((s) => s.admin)!;
  const logout = usePlatform((s) => s.logout);
  const navigate = useNavigate();
  const location = useLocation();
  const [open, setOpen] = React.useState(false);
  React.useEffect(() => setOpen(false), [location.pathname]);

  const brand = (
    <div className="flex h-14 items-center gap-2.5 border-b border-border px-4">
      <span className="flex size-8 items-center justify-center rounded-md bg-primary text-primary-foreground" aria-hidden>
        <ShieldCheck className="size-4" />
      </span>
      <div className="min-w-0">
        <p className="truncate text-sm font-semibold leading-tight">Platform Admin</p>
        <p className="text-xs text-muted-foreground">AgnoHire LMS</p>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-background lg:grid lg:grid-cols-[16rem_1fr]">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:rounded-md focus:bg-card focus:px-3 focus:py-2">
        Skip to content
      </a>
      <aside className="sticky top-0 hidden h-screen flex-col border-r border-border bg-sidebar lg:flex">
        {brand}
        <Sidebar />
      </aside>

      {open && (
        <div className="fixed inset-0 z-40 lg:hidden" role="dialog" aria-modal="true" aria-label="Navigation">
          <button className="absolute inset-0 bg-foreground/40" aria-label="Close navigation" onClick={() => setOpen(false)} />
          <aside className="absolute inset-y-0 left-0 flex w-72 max-w-[85%] flex-col bg-sidebar shadow-lg">
            <div className="flex items-center justify-between pr-2">
              <div className="flex-1">{brand}</div>
              <Button variant="ghost" size="icon" onClick={() => setOpen(false)} aria-label="Close menu"><X /></Button>
            </div>
            <Sidebar onNavigate={() => setOpen(false)} />
          </aside>
        </div>
      )}

      <div className="flex min-w-0 flex-col">
        <header className="sticky top-0 z-30 flex h-14 items-center justify-between gap-3 border-b border-border bg-card/90 px-4 backdrop-blur sm:px-6">
          <Button variant="ghost" size="icon" className="lg:hidden" onClick={() => setOpen(true)} aria-label="Open menu"><Menu /></Button>
          <div className="hidden text-sm text-muted-foreground lg:block">Platform administration</div>
          <div className="flex items-center gap-3">
            <span className="flex size-7 items-center justify-center rounded-full bg-accent text-xs font-semibold text-accent-foreground">{initials(admin.fullName)}</span>
            <span className="hidden text-sm font-medium sm:inline">{admin.fullName}</span>
            <Button variant="outline" size="sm" onClick={() => { logout(); navigate("/platform/login"); }}>
              <LogOut /> Sign out
            </Button>
          </div>
        </header>
        <main id="main" className="mx-auto w-full max-w-7xl flex-1 p-4 sm:p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
