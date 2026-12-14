import { Link } from "react-router-dom";
import { PageHeader } from "@/components/app/Common";
import { EmptyState } from "@/components/app/States";
import { Button } from "@/components/ui/button";

export function ComingSoon({ title }: { title: string }) {
  return (
    <div className="space-y-5">
      <PageHeader title={title} />
      <EmptyState title="Coming in a later release" description="This area is planned and will appear here once its module is delivered." />
    </div>
  );
}

export function NotFound() {
  return (
    <main className="flex min-h-[60vh] flex-col items-center justify-center gap-3 p-6 text-center">
      <p className="text-5xl font-semibold text-primary">404</p>
      <p className="text-lg font-medium">We couldn't find that page</p>
      <Button asChild><Link to="/">Go home</Link></Button>
    </main>
  );
}

export function Forbidden() {
  return (
    <div className="flex min-h-[50vh] flex-col items-center justify-center gap-3 p-6 text-center">
      <p className="text-lg font-medium">You don't have access to this page</p>
      <p className="max-w-md text-sm text-muted-foreground">Your role does not include this area. If you think this is a mistake, ask an institution administrator.</p>
      <Button asChild variant="outline"><Link to="/">Back to home</Link></Button>
    </div>
  );
}

export function FeatureUnavailable() {
  return (
    <div className="flex min-h-[50vh] flex-col items-center justify-center gap-3 p-6 text-center">
      <p className="text-lg font-medium">This feature is not available</p>
      <p className="max-w-md text-sm text-muted-foreground">It is not available for your institution right now.</p>
      <Button asChild variant="outline"><Link to="/">Back to home</Link></Button>
    </div>
  );
}

export function Splash() {
  return (
    <div className="flex min-h-screen items-center justify-center" role="status" aria-live="polite">
      <span className="size-8 animate-spin rounded-full border-2 border-primary border-t-transparent" />
      <span className="sr-only">Loading…</span>
    </div>
  );
}
