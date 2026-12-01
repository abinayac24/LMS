import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft } from "lucide-react";
import { useRef, useState, type FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router";

import {
  createRole,
  getRole,
  setRolePermissions,
  updateRole,
  type PlatformRoleDetail,
} from "@/api/platform";
import { useAuth } from "@/auth/AuthProvider";
import { Field } from "@/components/shared/Field";
import { FormSection } from "@/components/shared/FormSection";
import { useNotify } from "@/components/shared/Notifications";
import { PageHeader } from "@/components/shared/PageHeader";
import { describeError, ErrorState, LoadingState } from "@/components/shared/States";
import { Alert } from "@/components/ui/alert";
import { Button, buttonVariants } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/primitives";
import { fieldErrorsFrom } from "@/lib/errors";
import { newIdempotencyKey } from "@/lib/idempotency";
import { PermissionChecklist } from "@/modules/roles/PermissionChecklist";
import {
  ROLE_ERROR_MESSAGES,
  ROLE_KEY,
  ROLES_KEY,
  usePermissionCatalog,
} from "@/modules/roles/queries";

const CODE_SHAPE = /^[a-z][a-z0-9_]{1,63}$/;

interface FieldErrors {
  code?: string;
  name?: string;
  description?: string;
}

export function RoleFormPage() {
  const { roleId } = useParams();
  if (!roleId) {
    return <RoleForm role={null} />;
  }
  return <EditRole roleId={roleId} />;
}

function EditRole({ roleId }: { roleId: string }) {
  const query = useQuery({ queryKey: [...ROLE_KEY, roleId], queryFn: () => getRole(roleId) });
  if (query.isPending) {
    return <LoadingState label="Loading the role…" rows={4} />;
  }
  if (query.isError) {
    return <ErrorState error={query.error} onRetry={() => void query.refetch()} />;
  }
  if (query.data.is_system) {
    return (
      <div className="space-y-3">
        <PageHeader title={query.data.name} description="System roles cannot be changed." />
        <Link to={`/roles/${roleId}`} className={buttonVariants({ variant: "outline" })}>
          Back to the role
        </Link>
      </div>
    );
  }
  return <RoleForm key={`${query.data.id}-${query.data.version}`} role={query.data} />;
}

function RoleForm({ role }: { role: PlatformRoleDetail | null }) {
  const { permissions: held } = useAuth();
  const notify = useNotify();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const catalog = usePermissionCatalog();
  const [code, setCode] = useState("");
  const [name, setName] = useState(role?.name ?? "");
  const [description, setDescription] = useState(role?.description ?? "");
  const [selected, setSelected] = useState<Set<string>>(new Set(role?.permissions ?? []));
  const [errors, setErrors] = useState<FieldErrors>({});
  const [failure, setFailure] = useState<string | null>(null);
  // One key per submission of THIS form: a retry after a timeout cannot create a second role.
  const [key] = useState(newIdempotencyKey);
  // What the server already has, so a retry after a half-finished save repeats only what is left.
  const saved = useRef({
    name: role?.name ?? "",
    description: role?.description ?? "",
    version: role?.version ?? 1,
    permissions: [...(role?.permissions ?? [])].sort().join(","),
  });

  const save = useMutation({
    mutationFn: async () => {
      const permissionCodes = [...selected].sort();
      const trimmedDescription = description.trim();
      if (!role) {
        return createRole(
          {
            code,
            name: name.trim(),
            description: trimmedDescription || null,
            permission_codes: permissionCodes,
          },
          key,
        );
      }
      let latest: PlatformRoleDetail = role;
      if (name.trim() !== saved.current.name || trimmedDescription !== saved.current.description) {
        latest = await updateRole(role.id, {
          name: name.trim(),
          description: trimmedDescription || null,
          version: saved.current.version,
        });
        saved.current.name = name.trim();
        saved.current.description = trimmedDescription;
        saved.current.version = latest.version;
      }
      if (permissionCodes.join(",") !== saved.current.permissions) {
        latest = await setRolePermissions(role.id, {
          permission_codes: permissionCodes,
          version: saved.current.version,
        });
        saved.current.permissions = permissionCodes.join(",");
        saved.current.version = latest.version;
      }
      return latest;
    },
    onSuccess: (saved_role) => {
      void queryClient.invalidateQueries({ queryKey: ROLES_KEY });
      void queryClient.invalidateQueries({ queryKey: ROLE_KEY });
      notify({
        title: role ? "Role updated" : "Role created",
        description: `${saved_role.name} was saved.`,
      });
      navigate(`/roles/${saved_role.id}`);
    },
    onError: (error) => {
      const fields = fieldErrorsFrom(error);
      setErrors({
        ...(fields["code"] ? { code: fields["code"] } : {}),
        ...(fields["name"] ? { name: fields["name"] } : {}),
        ...(fields["description"] ? { description: fields["description"] } : {}),
      });
      if (!fields["code"] && !fields["name"] && !fields["description"]) {
        setFailure(describeError(error, ROLE_ERROR_MESSAGES));
      }
    },
  });

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (save.isPending) {
      return;
    }
    const found: FieldErrors = {};
    if (!role && !CODE_SHAPE.test(code)) {
      found.code =
        "Use 2 to 64 characters: lowercase letters, digits or underscores, starting with a letter.";
    }
    if (!name.trim()) {
      found.name = "Enter a name.";
    } else if (name.trim().length > 100) {
      found.name = "Use at most 100 characters.";
    }
    if (description.trim().length > 500) {
      found.description = "Use at most 500 characters.";
    }
    setErrors(found);
    setFailure(null);
    if (Object.keys(found).length === 0) {
      save.mutate();
    }
  }

  return (
    <div className="space-y-6">
      <Link
        to={role ? `/roles/${role.id}` : "/roles"}
        className="inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground"
      >
        <ArrowLeft className="size-4" aria-hidden="true" />
        {role ? "Back to the role" : "All roles"}
      </Link>
      <PageHeader
        title={role ? `Edit ${role.name}` : "Create a role"}
        description="You can only grant permissions that you hold yourself."
      />
      <form onSubmit={submit} noValidate className="space-y-6">
        {failure ? (
          <Alert variant="danger" role="alert">
            {failure}
          </Alert>
        ) : null}
        <FormSection title="Details" description="How the role is named and described.">
          {role ? null : (
            <Field
              id="role-code"
              label="Code"
              hint="A short identifier that cannot be changed later, for example support_lead."
              error={errors.code}
            >
              {(control) => (
                <Input
                  {...control}
                  autoComplete="off"
                  value={code}
                  disabled={save.isPending}
                  onChange={(event) => setCode(event.target.value)}
                />
              )}
            </Field>
          )}
          <Field id="role-name" label="Name" error={errors.name}>
            {(control) => (
              <Input
                {...control}
                autoComplete="off"
                value={name}
                disabled={save.isPending}
                onChange={(event) => setName(event.target.value)}
              />
            )}
          </Field>
          <Field
            id="role-description"
            label="Description"
            hint="Optional. Up to 500 characters."
            error={errors.description}
          >
            {(control) => (
              <Textarea
                {...control}
                rows={3}
                value={description}
                disabled={save.isPending}
                onChange={(event) => setDescription(event.target.value)}
              />
            )}
          </Field>
        </FormSection>
        <FormSection
          title="Permissions"
          description="Permissions you do not hold are shown but cannot be selected."
        >
          {catalog.isPending ? <LoadingState label="Loading permissions…" rows={3} /> : null}
          {catalog.isError ? (
            <ErrorState error={catalog.error} onRetry={() => void catalog.refetch()} />
          ) : null}
          {catalog.data ? (
            <PermissionChecklist
              catalog={catalog.data.items}
              selected={selected}
              held={held}
              onChange={setSelected}
              disabled={save.isPending}
            />
          ) : null}
        </FormSection>
        <div className="flex justify-end gap-2">
          <Link
            to={role ? `/roles/${role.id}` : "/roles"}
            className={buttonVariants({ variant: "outline" })}
          >
            Cancel
          </Link>
          <Button type="submit" disabled={save.isPending || catalog.isPending}>
            {save.isPending ? "Saving…" : role ? "Save changes" : "Create role"}
          </Button>
        </div>
      </form>
    </div>
  );
}
