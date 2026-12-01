import { useQuery } from "@tanstack/react-query";
import { Check, Copy } from "lucide-react";
import * as React from "react";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { api } from "@/lib/api";
import { toast } from "sonner";

/** Shown once after an account is created with a server-generated password. */
export function CredentialsDialog({
  credentials, onClose,
}: { credentials: { name: string; email: string; password: string } | null; onClose: () => void }) {
  const [copied, setCopied] = React.useState(false);
  React.useEffect(() => setCopied(false), [credentials]);
  return (
    <Dialog open={!!credentials} onOpenChange={(o) => !o && onClose()}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Account created - email not sent</DialogTitle>
          <DialogDescription>
            The welcome email could not be delivered to {credentials?.name}. Share this temporary password securely. It is shown only once; {credentials?.name} must change it at first sign-in.
          </DialogDescription>
        </DialogHeader>
        <dl className="grid gap-2 rounded-md bg-muted p-4 text-sm">
          <div className="flex justify-between gap-4"><dt className="text-muted-foreground">Email</dt><dd className="font-medium">{credentials?.email}</dd></div>
          <div className="flex justify-between gap-4"><dt className="text-muted-foreground">Temporary password</dt><dd className="font-mono font-semibold">{credentials?.password}</dd></div>
        </dl>
        <DialogFooter>
          <Button
            variant="outline"
            onClick={async () => {
              await navigator.clipboard?.writeText(credentials?.password ?? "");
              setCopied(true);
            }}
          >
            {copied ? <Check /> : <Copy />} {copied ? "Copied" : "Copy password"}
          </Button>
          <Button onClick={onClose}>Done</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

export function useCredentials() {
  const [credentials, setCredentials] = React.useState<{ name: string; email: string; password: string } | null>(null);
  const show = React.useCallback((created: any) => {
    if (created?.temporaryPassword) {
      setCredentials({ name: created.fullName, email: created.email, password: created.temporaryPassword });
    } else if (created?.invitationStatus === "queued") {
      toast.success(`Account created. The login details are being emailed to ${created.email}; they must set a new password at first sign-in.`);
    } else if (created?.emailSent) {
      toast.success(`Login details emailed to ${created.email}. They must set a new password at first sign-in.`);
    }
  }, []);
  return { credentials, show, close: () => setCredentials(null) };
}

/** Options for a select from a list endpoint (active records). */
export function useOptions(endpoint: string, label: (row: any) => string, params: Record<string, string | number> = {}, enabled = true) {
  const q = useQuery({
    queryKey: ["options", endpoint, params],
    enabled,
    queryFn: async () => (await api.get<any[]>(endpoint, { pageSize: 200, ...params })).data,
  });
  return { options: (q.data ?? []).map((r) => ({ value: r.id as string, label: label(r) })), rows: q.data ?? [], loading: q.isLoading };
}
