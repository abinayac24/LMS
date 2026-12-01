import { Lock } from "lucide-react";
import { Link } from "react-router";

import { buttonVariants } from "@/components/ui/button";

// Shown instead of a page the user's permissions do not open. It fetches nothing.
export function ForbiddenPage() {
  return (
    <div className="flex flex-col items-center gap-3 py-16 text-center">
      <Lock className="size-10 text-muted-foreground" aria-hidden="true" />
      <h1 className="text-2xl font-semibold">You do not have access to this page</h1>
      <p className="max-w-md text-sm text-muted-foreground">
        Your roles do not include a permission that opens it. Ask a platform owner if you need
        access.
      </p>
      <Link to="/dashboard" className={buttonVariants({ variant: "outline" })}>
        Go to the dashboard
      </Link>
    </div>
  );
}
