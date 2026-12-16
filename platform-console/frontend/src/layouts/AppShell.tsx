// The Super Admin application shell (spec 12.2): sidebar with the 18 modules (only those the user
// may open), top bar with the signed-in user and sign out, breadcrumbs, and a drawer on small
// screens. A skip link lets keyboard users jump straight to the page content.
// Features a collapsible sidebar on desktop and touch drawer on mobile with hamburger toggle.
import { LogOut, Menu } from "lucide-react";
import { useEffect, useState } from "react";
import { Outlet, useLocation, useNavigate } from "react-router";

import { useAuth, useCurrentUser } from "@/auth/AuthProvider";
import { Breadcrumbs } from "@/components/layout/Breadcrumbs";
import { SidebarNav } from "@/components/layout/SidebarNav";
import { ThemeToggle } from "@/components/layout/ThemeToggle";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog";
import { cn } from "@/lib/utils";

const SIDEBAR_COLLAPSED_KEY = "agnohire_sidebar_collapsed";

export function AppShell() {
  const me = useCurrentUser();
  const { signOut } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [drawerPath, setDrawerPath] = useState(location.pathname);
  const [isCollapsed, setIsCollapsed] = useState(() => {
    try {
      return localStorage.getItem(SIDEBAR_COLLAPSED_KEY) === "true";
    } catch {
      return false;
    }
  });

  useEffect(() => {
    try {
      localStorage.setItem(SIDEBAR_COLLAPSED_KEY, String(isCollapsed));
    } catch {
      // ignore localStorage errors in private browsing / sandboxes
    }
  }, [isCollapsed]);

  // Close the drawer after navigating (adjusting state during render, not in an effect).
  if (drawerPath !== location.pathname) {
    setDrawerPath(location.pathname);
    if (drawerOpen) {
      setDrawerOpen(false);
    }
  }

  async function handleSignOut() {
    await signOut();
    navigate("/login", { replace: true });
  }

  return (
    <div className="flex min-h-screen bg-background text-foreground">
      <a
        href="#main-content"
        className="sr-only z-50 rounded-md bg-card px-3 py-2 text-sm font-medium focus:not-sr-only focus:absolute focus:top-2 focus:left-2 focus:ring-2 focus:ring-ring"
      >
        Skip to content
      </a>

      {/* Desktop Collapsible Sidebar */}
      <aside
        className={cn(
          "hidden shrink-0 border-r border-border bg-card transition-all duration-300 ease-in-out lg:block print:hidden",
          isCollapsed ? "w-16" : "w-64",
        )}
        aria-label="Sidebar"
      >
        <div className="sticky top-0 flex h-screen flex-col">
          <div
            className={cn(
              "flex h-14 items-center border-b border-border/50 px-3",
              isCollapsed ? "justify-center" : "justify-between",
            )}
          >
            {isCollapsed ? (
              <Button
                variant="ghost"
                size="sm"
                className="h-8 w-8 p-0 text-muted-foreground hover:text-foreground"
                aria-label="Expand sidebar"
                onClick={() => setIsCollapsed(false)}
                title="Expand sidebar"
              >
                <Menu className="size-5" />
              </Button>
            ) : (
              <>
                <span className="truncate text-lg font-semibold text-primary">AgnoHire LMS</span>
                <Button
                  variant="ghost"
                  size="sm"
                  className="h-8 w-8 p-0 text-muted-foreground hover:text-foreground"
                  aria-label="Collapse sidebar"
                  onClick={() => setIsCollapsed(true)}
                  title="Collapse sidebar"
                >
                  <Menu className="size-5" />
                </Button>
              </>
            )}
          </div>
          <div
            className={cn(
              "flex-1 overflow-y-auto overflow-x-hidden px-2 py-3",
              isCollapsed ? "[scrollbar-width:none] [&::-webkit-scrollbar]:hidden" : "[scrollbar-width:thin]",
            )}
          >
            <SidebarNav collapsed={isCollapsed} />
          </div>
        </div>
      </aside>

      {/* Mobile Drawer (Touch to open / close) */}
      <Dialog open={drawerOpen} onOpenChange={setDrawerOpen}>
        <DialogContent className="top-0 left-0 h-full max-h-full w-72 max-w-[85vw] translate-x-0 translate-y-0 rounded-none p-0">
          <div className="flex h-14 items-center justify-between border-b border-border/50 px-4">
            <DialogTitle className="text-lg text-primary">AgnoHire LMS</DialogTitle>
          </div>
          <DialogDescription className="sr-only">Super Admin modules</DialogDescription>
          <div className="overflow-y-auto px-2 pb-4">
            <SidebarNav collapsed={false} />
          </div>
        </DialogContent>
      </Dialog>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-14 items-center gap-3 border-b border-border bg-card px-4 print:hidden">
          <Button
            variant="ghost"
            size="sm"
            className="lg:hidden"
            aria-label="Open navigation"
            onClick={() => setDrawerOpen(true)}
          >
            <Menu className="size-5" aria-hidden="true" />
          </Button>
          <div className="min-w-0 flex-1">
            <Breadcrumbs />
          </div>
          <div className="hidden text-right text-sm sm:block">
            <p className="font-medium">{me.full_name}</p>
            <p className="text-xs text-muted-foreground">{me.email}</p>
          </div>
          <ThemeToggle />
          <Button variant="outline" size="sm" onClick={() => void handleSignOut()}>
            <LogOut className="size-4" aria-hidden="true" />
            Sign out
          </Button>
        </header>
        <main id="main-content" tabIndex={-1} className="flex-1 p-4 outline-none md:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
