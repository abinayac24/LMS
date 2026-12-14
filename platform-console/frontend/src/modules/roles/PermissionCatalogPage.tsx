import { ArrowLeft } from "lucide-react";
import { Link } from "react-router";

import { listPermissions, type Permission } from "@/api/platform";
import { DataTable, type Column, type FilterDefinition } from "@/components/shared/DataTable";
import { PageHeader } from "@/components/shared/PageHeader";
import {
  actionLabel,
  PERMISSIONS_KEY,
  resourceLabel,
  usePermissionCatalog,
} from "@/modules/roles/queries";

const columns: Array<Column<Permission>> = [
  {
    id: "code",
    header: "Permission",
    sortField: "code",
    cell: (permission) => <span className="font-mono text-sm">{permission.code}</span>,
  },
  {
    id: "resource",
    header: "Resource",
    sortField: "resource",
    cell: (permission) => resourceLabel(permission.resource),
  },
  { id: "action", header: "Action", cell: (permission) => actionLabel(permission.action) },
  {
    id: "description",
    header: "Description",
    cell: (permission) => permission.description || "—",
  },
];

export function PermissionCatalogPage() {
  const catalog = usePermissionCatalog();
  const filters: FilterDefinition[] = [];
  if (catalog.data) {
    const resources = [...new Set(catalog.data.items.map((item) => item.resource))].sort();
    filters.push({
      param: "resource",
      label: "Resource",
      options: resources.map((resource) => ({ value: resource, label: resourceLabel(resource) })),
    });
  }

  return (
    <div className="space-y-6">
      <Link
        to="/roles"
        className="inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground"
      >
        <ArrowLeft className="size-4" aria-hidden="true" />
        All roles
      </Link>
      <PageHeader
        title="Permission catalog"
        description="Every permission the platform knows. Roles are made of these; the list itself is fixed."
      />
      <DataTable<Permission>
        queryKey={[...PERMISSIONS_KEY, "table"]}
        fetchPage={listPermissions}
        caption="Permission catalog"
        rowKey={(permission) => permission.id}
        columns={columns}
        defaultSort={{ field: "code", order: "asc" }}
        filters={filters}
        pageSize={25}
        emptyTitle="No permissions match"
        emptyDescription="Try a different resource."
      />
    </div>
  );
}
