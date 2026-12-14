import { Link } from "react-router-dom";
import * as React from "react";
import { P } from "@/lib/permissions";
import { formatDateTime } from "@/lib/utils";
import { useAuth } from "@/stores/authStore";

const WARN_DAYS = 7;

/**
 * Staff-only notice about the institution's plan: shown in the last week of a term, in the grace
 * period and once restricted. Students never receive the data this reads (the server sends them only
 * the per-feature effect), so they can never see it.
 */
export function PlanBanner() {
  const ent = useAuth((s) => s.session?.entitlements);
  const can = useAuth((s) => s.can);
  const [now, setNow] = React.useState(() => Date.now());
  React.useEffect(() => {
    const id = window.setInterval(() => setNow(Date.now()), 30_000);
    return () => window.clearInterval(id);
  }, []);
  if (ent?.licenseSuspended) {
    // Takes precedence over the plan dates: nothing can be changed until the license is reactivated.
    return (
      <div
        role="status"
        className="flex flex-wrap items-center justify-between gap-2 bg-danger-subtle px-4 py-2 text-sm text-danger-text"
      >
        <span>
          This institution&apos;s license is suspended. You can sign in and view everything, but
          creating, changing and deleting are turned off until it is reactivated.
        </span>
        <span>Contact your provider.</span>
      </div>
    );
  }
  if (!ent?.termEnd) return null;
  const end = new Date(ent.termEnd).getTime();
  const graceEnd = ent.graceEndsAt ? new Date(ent.graceEndsAt).getTime() : end;
  let tone = "";
  let text = "";
  if (now < end) {
    if (end - now > WARN_DAYS * 86_400_000) return null;
    tone = "bg-warning-subtle text-warning-text";
    text = `Your plan ends on ${formatDateTime(ent.termEnd)}.`;
  } else if (now < graceEnd) {
    tone = "bg-warning-subtle text-warning-text";
    text = `Your plan has ended. Everything still works until ${formatDateTime(ent.graceEndsAt)}. Renew to avoid restrictions.`;
  } else {
    tone = "bg-danger-subtle text-danger-text";
    text = "Your plan has ended. Some features are read-only or unavailable until it is renewed.";
  }
  return (
    <div role="status" className={`flex flex-wrap items-center justify-between gap-2 px-4 py-2 text-sm ${tone}`}>
      <span>{text}</span>
      {can(P.PLAN_VIEW) ? (
        <Link to="/app/plan" className="font-medium underline">Open My plan</Link>
      ) : (
        <span>Ask an institution administrator to renew it.</span>
      )}
    </div>
  );
}
