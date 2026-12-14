import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { AuthLayout } from "@/layouts/AuthLayout";

export function SessionLoading() {
  return (
    <AuthLayout title="Loading">
      <p role="status" className="text-sm text-muted-foreground">
        Loading…
      </p>
    </AuthLayout>
  );
}

export function CenteredMessage({
  title,
  message,
  actionLabel,
  onAction,
}: {
  title: string;
  message: string;
  actionLabel: string;
  onAction: () => void;
}) {
  return (
    <AuthLayout title={title}>
      <Alert variant="danger" role="alert">
        {message}
      </Alert>
      <Button variant="outline" className="mt-4" onClick={onAction}>
        {actionLabel}
      </Button>
    </AuthLayout>
  );
}
