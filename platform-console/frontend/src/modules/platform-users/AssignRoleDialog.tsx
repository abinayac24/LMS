import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState, type FormEvent } from "react";

import { assignRole, type RoleAssignment } from "@/api/platform";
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
import { newIdempotencyKey } from "@/lib/idempotency";
import { USER_KEY, USERS_KEY, useRoleOptions } from "@/modules/platform-users/queries";

const MESSAGES = {
  ESCALATION_DENIED:
    "You can only give a role whose permissions you hold yourself, and only to someone with no more permissions than you.",
  ROLE_ALREADY_ASSIGNED: "This person already has that role.",
  CANNOT_CHANGE_OWN_ASSIGNMENT: "You cannot change your own roles.",
  IDEMPOTENCY_IN_PROGRESS: "This role is already being assigned. Wait a moment.",
} as const;

interface FieldErrors {
  role?: string;
  expires?: string;
}

// End of the chosen day, UTC: an assignment "until 30 June" works through 30 June.
function endOfDay(date: string): string {
  return `${date}T23:59:59Z`;
}

export function AssignRoleDialog({
  open,
  onOpenChange,
  userId,
  userName,
  held,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  userId: string;
  userName: string;
  // Role ids the person already holds (live), left out of the choices.
  held: ReadonlySet<string>;
}) {
  const notify = useNotify();
  const queryClient = useQueryClient();
  const roles = useRoleOptions(open);
  const [roleId, setRoleId] = useState("");
  const [expires, setExpires] = useState("");
  const [errors, setErrors] = useState<FieldErrors>({});
  const [failure, setFailure] = useState<string | null>(null);
  const [key, setKey] = useState(newIdempotencyKey);

  useEffect(() => {
    if (open) {
      setRoleId("");
      setExpires("");
      setErrors({});
      setFailure(null);
      setKey(newIdempotencyKey());
    }
  }, [open]);

  const assign = useMutation({
    mutationFn: (): Promise<RoleAssignment> =>
      assignRole(userId, { role_id: roleId, expires_at: expires ? endOfDay(expires) : null }, key),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: USER_KEY });
      void queryClient.invalidateQueries({ queryKey: USERS_KEY });
      notify({ title: "Role assigned", description: `${userName} now has the role.` });
      onOpenChange(false);
    },
    onError: (error) => setFailure(describeError(error, MESSAGES)),
  });

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (assign.isPending) {
      return;
    }
    const found: FieldErrors = {};
    if (!roleId) {
      found.role = "Choose a role.";
    }
    if (expires && new Date(endOfDay(expires)).getTime() <= Date.now()) {
      found.expires = "Choose a date in the future, or leave it empty for no end date.";
    }
    setErrors(found);
    setFailure(null);
    if (!found.role && !found.expires) {
      assign.mutate();
    }
  }

  const choices = (roles.data?.items ?? []).filter((role) => !held.has(role.id));

  return (
    <Dialog open={open} onOpenChange={(next) => !assign.isPending && onOpenChange(next)}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Assign a role</DialogTitle>
          <DialogDescription>
            Choose a role for {userName}. Permissions take effect on their next request.
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={submit} noValidate className="space-y-4">
          {failure ? (
            <Alert variant="danger" role="alert">
              {failure}
            </Alert>
          ) : null}
          <Field
            id="assign-role"
            label="Role"
            error={errors.role ?? (roles.isError ? describeError(roles.error) : undefined)}
          >
            {(control) => (
              <NativeSelect
                {...control}
                value={roleId}
                disabled={assign.isPending || roles.isPending}
                onChange={(event) => setRoleId(event.target.value)}
              >
                <option value="">{roles.isPending ? "Loading roles…" : "Select a role"}</option>
                {choices.map((role) => (
                  <option key={role.id} value={role.id}>
                    {role.name}
                  </option>
                ))}
              </NativeSelect>
            )}
          </Field>
          <Field
            id="assign-expires"
            label="Ends on (optional)"
            hint="Leave empty for no end date."
            error={errors.expires}
          >
            {(control) => (
              <Input
                {...control}
                type="date"
                value={expires}
                disabled={assign.isPending}
                onChange={(event) => setExpires(event.target.value)}
              />
            )}
          </Field>
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={assign.isPending}>
              {assign.isPending ? "Assigning…" : "Assign role"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
