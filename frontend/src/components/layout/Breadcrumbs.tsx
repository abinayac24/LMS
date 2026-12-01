import { ChevronRight } from "lucide-react";
import { Fragment } from "react";
import { Link, useLocation, useMatches } from "react-router";

import { moduleForPath } from "@/modules/registry";

export interface CrumbHandle {
  // The label of this route's own page, e.g. "Invitations" or "User details".
  crumb?: string;
}

// "Module > Page". The module comes from the registry, the page from the route's `handle.crumb`.
export function Breadcrumbs() {
  const location = useLocation();
  const matches = useMatches();
  const module = moduleForPath(location.pathname);
  const page = [...matches]
    .reverse()
    .map((match) => (match.handle as CrumbHandle | undefined)?.crumb)
    .find(Boolean);

  const crumbs: Array<{ label: string; to?: string }> = [];
  if (module) {
    crumbs.push({ label: module.title, to: module.links?.[0]?.path ?? module.path });
  }
  if (page && page !== module?.title) {
    crumbs.push({ label: page });
  }
  if (!crumbs.length) {
    return null;
  }

  return (
    <nav aria-label="Breadcrumb">
      <ol className="flex min-w-0 items-center gap-1 text-sm">
        {crumbs.map((crumb, index) => {
          const last = index === crumbs.length - 1;
          return (
            <Fragment key={`${crumb.label}-${index}`}>
              <li className="flex min-w-0 items-center gap-1 truncate">
                {index > 0 ? (
                  <ChevronRight
                    className="size-3.5 shrink-0 text-muted-foreground"
                    aria-hidden="true"
                  />
                ) : null}
                {last || !crumb.to ? (
                  <span aria-current={last ? "page" : undefined} className="font-medium">
                    {crumb.label}
                  </span>
                ) : (
                  <Link to={crumb.to} className="text-muted-foreground hover:text-foreground">
                    {crumb.label}
                  </Link>
                )}
              </li>
            </Fragment>
          );
        })}
      </ol>
    </nav>
  );
}
