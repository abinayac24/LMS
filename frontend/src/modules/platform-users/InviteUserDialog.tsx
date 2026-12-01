import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState, type FormEvent } from "react";

import { invitePlatformUser } from "@/api/platform";
import { Field } from "@/components/shared/Field";
import { useNotify } from "@/components/shared/Notifications";
import { describeError } from "@/components/shared/States";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { NativeSelect } from "@/components/ui/primitives";
import { fieldErrorsFrom } from "@/lib/errors";
import { newIdempotencyKey } from "@/lib/idempotency";
import { INVITATIONS_KEY, USERS_KEY, useRoleOptions } from "@/modules/platform-users/queries";

const EMAIL_SHAPE = /^[^@\s]+@[^@\s]+$/;

const MESSAGES = {
  ESCALATION_DENIED:
    "You can only invite someone into a role whose permissions you hold yourself. Choose a role with fewer permissions.",
  INVITATION_NOT_POSSIBLE: "An invitation cannot be created for this email address.",
  INVITATION_ALREADY_PENDING: "There is already a pending invitation for this email address.",
  INVALID_ROLE: "That role cannot be used for a platform invitation.",
  IDEMPOTENCY_IN_PROGRESS: "This invitation is already being created. Wait a moment.",
} as const;

interface FieldErrors {
  email?: string;
  role?: string;
}

export function InviteUserDialog({
  open,
  onOpenChange,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const notify = useNotify();
  const queryClient = useQueryClient();
  const roles = useRoleOptions(open);
  const [email, setEmail] = useState("");
  const [roleId, setRoleId] = useState("");
  const [errors, setErrors] = useState<FieldErrors>({});
  const [failure, setFailure] = useState<string | null>(null);
  // One key per submission: reused by every retry of THIS form, renewed when it is reopened.
  const [key, setKey] = useState(newIdempotencyKey);

  useEffect(() => {
    if (open) {
      setEmail("");
      setRoleId("");
      setErrors({});
      setFailure(null);
      setKey(newIdempotencyKey());
    }
  }, [open]);

  const invite = useMutation({
    mutationFn: () => invitePlatformUser({ email: email.trim(), role_id: roleId }, key),
    onSuccess: (invitation) => {
      void queryClient.invalidateQueries({ queryKey: INVITATIONS_KEY });
      void queryClient.invalidateQueries({ queryKey: USERS_KEY });
      if (invitation.email_queued === false) {
        notify({
          tone: "info",
          title: "Invitation created",
          description: "The email could not be queued. Use Resend on the Invitations page.",
        });
      } else {
        notify({ title: "Invitation sent", description: "The link was emailed to the invitee." });
      }
      onOpenChange(false);
    },
    onError: (error) => {
      const fields = fieldErrorsFrom(error);
      if (fields["email"]) {
        setErrors({ email: fields["email"] });
      } else {
        setFailure(describeError(error, MESSAGES));
      }
    },
  });

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (invite.isPending) {
      return;
    }
    const found: FieldErrors = {};
    if (!email.trim()) {
      found.email = "Enter an email address.";
    } else if (!EMAIL_SHAPE.test(email.trim())) {
      found.email = "Enter a valid email address.";
    }
    if (!roleId) {
      found.role = "Choose a role.";
    }
    setErrors(found);
    setFailure(null);
    if (!found.email && !found.role) {
      invite.mutate();
    }
  }

  return (
    <Dialog open={open} onOpenChange={(next) => !invite.isPending && onOpenChange(next)}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Invite a platform user</DialogTitle>
          <DialogDescription>
            They receive an email with a one-time link to set a password. The role decides what they
            can do on the platform.
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={submit} noValidate className="space-y-4">
          {failure ? (
            <Alert variant="danger" role="alert">
              {failure}
            </Alert>
          ) : null}
          <Field id="invite-email" label="Email address" error={errors.email}>
            {(control) => (
              <Input
                {...control}
                type="email"
                autoComplete="off"
                value={email}
                disabled={invite.isPending}
                onChange={(event) => setEmail(event.target.value)}
              />
            )}
          </Field>
          <Field
            id="invite-role"
            label="Role"
            hint="Platform accounts are separate from tenant accounts: use a work address that has no tenant account."
            error={errors.role ?? (roles.isError ? describeError(roles.error) : undefined)}
          >
            {(control) => (
              <NativeSelect
                {...control}
                value={roleId}
                disabled={invite.isPending || roles.isPending}
                onChange={(event) => setRoleId(event.target.value)}
              >
                <option value="">{roles.isPending ? "Loading roles…" : "Select a role"}</option>
                {(roles.data?.items ?? []).map((role) => (
                  <option key={role.id} value={role.id}>
                    {role.name}
                  </option>
                ))}
              </NativeSelect>
            )}
          </Field>
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={invite.isPending}>
              {invite.isPending ? "Sending…" : "Send invitation"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
