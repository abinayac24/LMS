import { NavLink, useLocation } from "react-router";

import { usePermissions } from "@/auth/AuthProvider";
import { canAny } from "@/auth/permissions";
import { cn } from "@/lib/utils";
import { MODULES, moduleForPath } from "@/modules/registry";

// The module list, filtered by permission (visibility only; the server enforces). Built modules
// show their sub-pages; unbuilt ones are marked "Soon" and open their placeholder page.
// Supports collapsed mode for a slim icon-only sidebar.
interface SidebarNavProps {
  collapsed?: boolean;
}

export function SidebarNav({ collapsed = false }: SidebarNavProps) {
  const permissions = usePermissions();
  const location = useLocation();
  const current = moduleForPath(location.pathname);
  const visible = MODULES.filter((module) => canAny(permissions, module.anyOf));

  return (
    <nav aria-label="Super Admin modules">
      <ul className="space-y-0.5">
        {visible.map((module) => {
          const Icon = module.icon;
          const links = (module.links ?? []).filter((link) => canAny(permissions, link.anyOf));
          const isCurrent = current?.id === module.id;
          const target = links[0]?.path ?? module.path;
          return (
            <li key={module.id}>
              <NavLink
                to={target}
                end={!links.length}
                aria-current={isCurrent ? "page" : undefined}
                title={collapsed ? module.title : undefined}
                className={cn(
                  "flex items-center gap-2 rounded-md px-3 py-2 text-sm hover:bg-muted focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none transition-colors",
                  isCurrent ? "bg-muted font-medium text-foreground" : "text-muted-foreground",
                  collapsed && "justify-center px-2 py-2.5",
                )}
              >
                <Icon className="size-4 shrink-0" aria-hidden="true" />
                {!collapsed ? (
                  <>
                    <span className="flex-1 truncate">{module.title}</span>
                    {module.status === "placeholder" ? (
                      <span className="rounded bg-border px-1.5 text-[10px] font-medium uppercase">
                        Soon
                      </span>
                    ) : null}
                  </>
                ) : null}
              </NavLink>
              {!collapsed && isCurrent && links.length > 1 ? (
                <ul className="mt-0.5 mb-1 ml-9 space-y-0.5">
                  {links.map((link) => (
                    <li key={link.path}>
                      <NavLink
                        to={link.path}
                        end
                        className={({ isActive }) =>
                          cn(
                            "block rounded-md px-2 py-1.5 text-sm hover:bg-muted focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none",
                            isActive ? "font-medium text-primary" : "text-muted-foreground",
                          )
                        }
                      >
                        {link.label}
                      </NavLink>
                    </li>
                  ))}
                </ul>
              ) : null}
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
