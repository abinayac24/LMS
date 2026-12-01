import { Compass } from "lucide-react";
import { Link } from "react-router";

import { buttonVariants } from "@/components/ui/button";

export function NotFoundPage() {
  return (
    <div className="flex flex-col items-center gap-3 py-16 text-center">
      <Compass className="size-10 text-muted-foreground" aria-hidden="true" />
      <h1 className="text-2xl font-semibold">Page not found</h1>
      <p className="max-w-md text-sm text-muted-foreground">
        The address does not match any page. It may have been mistyped or moved.
      </p>
      <Link to="/dashboard" className={buttonVariants({ variant: "outline" })}>
        Go to the dashboard
      </Link>
    </div>
  );
}
