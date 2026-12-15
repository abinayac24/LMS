import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, History, MoreHorizontal, Plus, Trash2 } from "lucide-react";
import * as React from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { AuditHistoryDialog } from "@/components/app/AuditHistory";
import { hasBlockers, ImpactPanel, useImpact } from "@/components/app/ImpactPanel";
import { Breadcrumbs, ConfirmDialog, PageHeader, PermissionGate, SearchBox, StatusBadge } from "@/components/app/Common";
import { DataTable, type DataColumn, type SortState } from "@/components/app/DataTable";
import { FormDialog, type FieldConfig } from "@/components/app/FormDialog";
import { Button } from "@/components/ui/button";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger } from "@/components/ui/dropdown-menu";
import { Input, Select } from "@/components/ui/form-controls";
import { api, downloadFile, errorMessage, type Query } from "@/lib/api";
import { P } from "@/lib/permissions";
import { useAuth } from "@/stores/authStore";

export type Row = Record<string, any> & { id: string };

export interface FilterConfig {
  name: string;
  label: string;
  options?: { value: string; label: string }[];
  optionsFrom?: { endpoint: string; label: (row: any) => string };
  /** Free-text filter (exact match on the API side), e.g. a city. */
  text?: boolean;
}

/** Granular per-action permissions; any that are missing fall back to `managePermission`. */
export interface ActionPermissions {
  create?: string;
  update?: string;
  activate?: string;
  deactivate?: string;
}

export interface RowAction {
  label: string;
  icon?: React.ReactNode;
  destructive?: boolean;
  /** Return false to hide the action for this row. */
  when?: (row: Row) => boolean;
  permission?: string;
  run: (row: Row) => void;
}

export interface ResourceConfig {
  title: string;
  description?: string;
  /** API collection path, e.g. "/campuses". */
  endpoint: string;
  singular: string;
  columns: DataColumn<Row>[];
  fields: FieldConfig[];
  readPermission: string;
  managePermission: string;
  filters?: FilterConfig[];
  /** Show the Active/Inactive status filter and deactivate/activate actions (default true). */
  statusActions?: boolean;
  /** API verbs for deactivate/activate when the resource supports them. */
  defaultSort?: string;
  searchPlaceholder?: string;
  rowActions?: RowAction[];
  /** Called with the API response after a successful create (e.g. show a generated password). */
  onCreated?: (created: any) => void;
  headerActions?: React.ReactNode;
  createLabel?: string;
  onRowClick?: (row: Row) => void;
  /** Heading of the empty state when nothing has been created (default: "No <title> created yet."). */
  emptyTitle?: string;
  emptyDescription?: string;
  /** Hide the create button (default true). */
  canCreate?: boolean;
  /** Reshape the create payload (e.g. nest an enrollment). */
  transformCreate?: (payload: Record<string, any>) => Record<string, any>;
  /** Status filter options (default Active/Inactive). */
  statusOptions?: { value: string; label: string }[];
  /** Status values that mean "deactivated" (default ["inactive"]). */
  inactiveStatuses?: string[];
  /** Always sent with the list request (e.g. a fixed role filter). */
  fixedParams?: Query;
  /** Wider create dialog. */
  wideForm?: boolean;
  /** Show the status filter even when generic activate/deactivate is off (lifecycle resources). */
  showStatusFilter?: boolean;
  /** Per-action permission keys (create / update / activate / deactivate). */
  actionPermissions?: ActionPermissions;
  /** The API exposes `GET {endpoint}/{id}/dependents`: shown before deactivating. */
  dependents?: boolean;
  /** Audit entity type; adds a "View history" action for users with audit.read. */
  historyEntity?: string;
  /** Show the record's impact (from `{endpoint}/{id}/dependents`) when editing it. */
  editImpact?: boolean;
  /** Field that is only shown when the impact needs confirmation (it carries `confirmImpact`). */
  impactConfirmField?: string;
  /** Heading of the "needs confirmation" group in the edit-impact panel. */
  editImpactConfirmTitle?: string;
  /** Hide Edit for rows the API would refuse to edit (closed records, default catalogue entries). */
  canEdit?: (row: Row) => boolean;
  /** Row click opens this detail route. */
  detailPath?: (row: Row) => string;
  /** Shows "Section / Title" breadcrumbs above the header. */
  breadcrumbSection?: string;
  /** The API exposes `GET {endpoint}/export` (CSV): shows "Export CSV" for users with data.export. */
  exportable?: boolean;
  /** Viewing only (e.g. the student portal): no row actions, no create, no status filter. */
  readOnly?: boolean;
  /** The API has `DELETE {endpoint}/{id}`: adds Delete to the row menu (needs the deactivate permission). */
  deletable?: boolean;
  /** Increment to open the create dialog from outside (e.g. an "Add" tab). */
  createSignal?: number;
}

function FilterSelect({ filter, value, onChange }: { filter: FilterConfig; value: string; onChange: (v: string) => void }) {
  const src = filter.optionsFrom;
  const query = useQuery({
    queryKey: ["options", src?.endpoint],
    enabled: !!src,
    queryFn: async () => (await api.get<any[]>(src!.endpoint, { pageSize: 200 })).data,
  });
  if (filter.text) {
    return <Input aria-label={filter.label} placeholder={filter.label} value={value} onChange={(e) => onChange(e.target.value)} className="w-full sm:w-40" />;
  }
  const options = src ? (query.data ?? []).map((r) => ({ value: r.id, label: src.label(r) })) : (filter.options ?? []);
  return (
    <Select aria-label={filter.label} value={value} onChange={(e) => onChange(e.target.value)} className="w-full sm:w-48">
      <option value="">{filter.label}: all</option>
      {options.map((o) => (
        <option key={o.value} value={o.value}>
          {o.label}
        </option>
      ))}
    </Select>
  );
}

export function useListQuery<T = Row>(endpoint: string, params: Query) {
  return useQuery({
    queryKey: [endpoint, params],
    queryFn: () => api.get<T[]>(endpoint, params),
    placeholderData: keepPreviousData,
  });
}

export function useInvalidate() {
  const qc = useQueryClient();
  return React.useCallback(
    (...prefixes: string[]) => {
      for (const p of prefixes) qc.invalidateQueries({ queryKey: [p] });
      qc.invalidateQueries({ queryKey: ["options"] });
      qc.invalidateQueries({ queryKey: ["overview"] });
    },
    [qc],
  );
}

export function ResourcePage({ config }: { config: ResourceConfig }) {
  const {
    endpoint, singular, columns, fields, filters = [], statusActions = true, defaultSort, rowActions = [],
    managePermission, canCreate = true, statusOptions, inactiveStatuses = ["inactive"], fixedParams,
  } = config;
  const [page, setPage] = React.useState(1);
  const [q, setQ] = React.useState("");
  const [status, setStatus] = React.useState("");
  const [sort, setSort] = React.useState<SortState | null>(null);
  const [filterValues, setFilterValues] = React.useState<Record<string, string>>({});
  const [editing, setEditing] = React.useState<Row | null>(null);
  const [creating, setCreating] = React.useState(false);
  React.useEffect(() => { if (config.createSignal) setCreating(true); }, [config.createSignal]);
  const [confirm, setConfirm] = React.useState<{ row: Row; to: "activate" | "deactivate" } | null>(null);
  const [deleting, setDeleting] = React.useState<Row | null>(null);
  const invalidate = useInvalidate();
  const can = useAuth((s) => s.can);
  const navigate = useNavigate();
  const ap = config.actionPermissions ?? {};
  const allowed = (key?: string) => can(key ?? managePermission);
  const mayCreate = canCreate && !config.readOnly && can(ap.create ?? managePermission);
  const [history, setHistory] = React.useState<Row | null>(null);
  const deactivating = !!config.dependents && confirm?.to === "deactivate";
  const deps = useImpact(deactivating ? `${endpoint}/${confirm!.row.id}/dependents` : null);
  const editImpact = useImpact(config.editImpact && editing ? `${endpoint}/${editing.id}/dependents` : null);

  const params: Query = {
    page, pageSize: 25, q, status,
    sort: sort ? `${sort.desc ? "-" : ""}${sort.key}` : defaultSort,
    ...filterValues,
    ...fixedParams,
  };
  const list = useListQuery(endpoint, params);
  const [exporting, setExporting] = React.useState(false);

  /** Downloads the CSV for the list as currently filtered and sorted (not just this page). */
  const exportCsv = async () => {
    setExporting(true);
    try {
      const { page: _page, pageSize: _size, ...filters } = params;
      const { blob, filename, truncated } = await downloadFile(`${endpoint}/export`, filters);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = filename;
      link.click();
      URL.revokeObjectURL(url);
      if (truncated) toast.warning("Only the first 5,000 rows were exported. Narrow the filters to export the rest.");
      else toast.success("Export downloaded");
    } catch (e) {
      toast.error(errorMessage(e));
    } finally {
      setExporting(false);
    }
  };

  const create = useMutation({
    mutationFn: (payload: Record<string, any>) => api.post<any>(endpoint, payload),
    onSuccess: ({ data }) => {
      invalidate(endpoint);
      toast.success(`${config.singular[0].toUpperCase()}${config.singular.slice(1)} created`);
      config.onCreated?.(data);
    },
  });
  const update = useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: Record<string, any> }) => api.patch(`${endpoint}/${id}`, payload),
    onSuccess: () => {
      invalidate(endpoint);
      toast.success("Changes saved");
    },
  });
  const toggle = useMutation({
    mutationFn: ({ id, to }: { id: string; to: "activate" | "deactivate" }) => api.post(`${endpoint}/${id}/${to}`),
    onSuccess: (_, { to }) => {
      invalidate(endpoint);
      toast.success(to === "deactivate" ? `${singular} deactivated` : `${singular} activated`);
      setConfirm(null);
    },
    onError: (e) => {
      toast.error(errorMessage(e));
      setConfirm(null);
    },
  });

  const remove = useMutation({
    mutationFn: (id: string) => api.del(`${endpoint}/${id}`),
    onSuccess: () => {
      invalidate(endpoint);
      toast.success(`${singular[0].toUpperCase()}${singular.slice(1)} deleted`);
      setDeleting(null);
    },
    onError: (e) => {
      toast.error(errorMessage(e)); // e.g. still used by other records
      setDeleting(null);
    },
  });

  const allColumns: DataColumn<Row>[] = [
    ...columns,
    {
      id: "actions",
      header: "",
      className: "w-12 text-right",
      cell: (row) => {
        const extra = rowActions.filter((a) => (!a.when || a.when(row)) && (!a.permission || can(a.permission)));
        return (
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="ghost" size="icon" aria-label={`Actions for ${row.name ?? row.fullName ?? row.title ?? row.label ?? singular}`} onClick={(e) => e.stopPropagation()}>
                <MoreHorizontal />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" onClick={(e) => e.stopPropagation()}>
              {extra.map((a) => (
                <DropdownMenuItem key={a.label} destructive={a.destructive} onSelect={() => a.run(row)}>
                  {a.icon}
                  {a.label}
                </DropdownMenuItem>
              ))}
              {extra.length > 0 && <DropdownMenuSeparator />}
              {config.historyEntity && can(P.AUDIT_READ) && (
                <DropdownMenuItem onSelect={() => setHistory(row)}>
                  <History />
                  View history
                </DropdownMenuItem>
              )}
              {fields.length > 0 && allowed(ap.update) && (!config.canEdit || config.canEdit(row)) && <DropdownMenuItem onSelect={() => setEditing(row)}>Edit</DropdownMenuItem>}
              {statusActions &&
                (inactiveStatuses.includes(row.status) ? (
                  allowed(ap.activate) && <DropdownMenuItem onSelect={() => setConfirm({ row, to: "activate" })}>Activate</DropdownMenuItem>
                ) : (
                  allowed(ap.deactivate) && (
                    <DropdownMenuItem destructive onSelect={() => setConfirm({ row, to: "deactivate" })}>
                      Deactivate
                    </DropdownMenuItem>
                  )
                ))}
              {config.deletable && allowed(ap.deactivate) && (
                <>
                  <DropdownMenuSeparator />
                  <DropdownMenuItem destructive onSelect={() => setDeleting(row)}>
                    <Trash2 />
                    Delete
                  </DropdownMenuItem>
                </>
              )}
            </DropdownMenuContent>
          </DropdownMenu>
        );
      },
    },
  ];

  const editFields = config.impactConfirmField && !editImpact.data?.requiresConfirmation
    ? fields.filter((f) => f.name !== config.impactConfirmField)
    : fields;
  const rows = (list.data?.data ?? []) as Row[];
  const filtered = !!(q || status || Object.values(filterValues).some(Boolean));

  return (
    <div className="space-y-5">
      {config.breadcrumbSection && <Breadcrumbs items={[{ label: config.breadcrumbSection }, { label: config.title }]} />}
      <PageHeader
        title={config.title}
        description={config.description}
        actions={
          <>
            {config.headerActions}
            {config.exportable && can(P.EXPORT_DATA) && (
              <Button variant="outline" onClick={exportCsv} loading={exporting}>
                <Download /> Export CSV
              </Button>
            )}
            <PermissionGate permission={canCreate && !config.readOnly ? (ap.create ?? managePermission) : "__never__"}>
              <Button onClick={() => setCreating(true)}>
                <Plus /> {config.createLabel ?? `New ${singular}`}
              </Button>
            </PermissionGate>
          </>
        }
      />

      <div className="flex flex-col gap-2 sm:flex-row sm:flex-wrap sm:items-center">
        <SearchBox value={q} placeholder={config.searchPlaceholder ?? `Search ${config.title.toLowerCase()}…`} onChange={(v) => { setQ(v); setPage(1); }} />
        {filters.map((f) => (
          <FilterSelect key={f.name} filter={f} value={filterValues[f.name] ?? ""} onChange={(v) => { setFilterValues((s) => ({ ...s, [f.name]: v })); setPage(1); }} />
        ))}
        {(statusActions || config.showStatusFilter) && !config.readOnly && (
          <Select aria-label="Status" value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }} className="w-full sm:w-40">
            <option value="">Status: all</option>
            {(statusOptions ?? [{ value: "active", label: "Active" }, { value: "inactive", label: "Inactive" }]).map((o) => (
              <option key={o.value} value={o.value}>{o.label}</option>
            ))}
          </Select>
        )}
      </div>

      <DataTable
        columns={config.readOnly ? columns : allColumns}
        rows={rows}
        rowKey={(r) => r.id}
        loading={list.isFetching}
        error={list.error}
        onRetry={() => list.refetch()}
        total={list.data?.meta.total ?? 0}
        page={page}
        pageSize={25}
        onPageChange={setPage}
        sort={sort}
        onSortChange={(s) => { setSort(s); setPage(1); }}
        emptyTitle={filtered ? `No ${config.title.toLowerCase()} match your filters` : (config.emptyTitle ?? `No ${config.title.toLowerCase()} created yet.`)}
        emptyAction={!filtered && mayCreate ? <Button onClick={() => setCreating(true)}><Plus /> New {singular}</Button> : undefined}
        emptyDescription={
          filtered
            ? "Try clearing the search or filters."
            : mayCreate
              ? config.emptyDescription
              : `Nothing to show here yet. You can view ${config.title.toLowerCase()} in your access scope; they are created by an administrator.`
        }
        onRowClick={config.detailPath ? (row) => navigate(config.detailPath!(row)) : config.onRowClick}
      />

      <FormDialog
        open={creating}
        onOpenChange={setCreating}
        title={`New ${singular}`}
        fields={fields}
        wide={config.wideForm}
        transform={config.transformCreate}
        onSubmit={(payload) => create.mutateAsync(payload)}
      />
      <FormDialog
        open={!!editing}
        onOpenChange={(o) => !o && setEditing(null)}
        title={`Edit ${singular}`}
        fields={editFields}
        notice={config.editImpact ? <ImpactPanel impact={editImpact.data} loading={editImpact.isLoading} error={editImpact.error} confirmTitle={config.editImpactConfirmTitle} /> : undefined}
        submitDisabled={hasBlockers(editImpact.data)}
        initial={editing}
        onSubmit={(payload) =>
          update.mutateAsync({ id: editing!.id, payload: editing!.version !== undefined ? { ...payload, version: editing!.version } : payload })
        }
      />
      <ConfirmDialog
        open={!!deleting}
        onOpenChange={(o) => !o && setDeleting(null)}
        destructive
        title={`Delete this ${singular} permanently?`}
        description={`${deleting?.name ?? deleting?.title ?? deleting?.label ?? "This " + singular} will be removed and this cannot be undone. A record that other records still use cannot be deleted; deactivate it instead.`}
        confirmLabel="Delete"
        loading={remove.isPending}
        onConfirm={() => deleting && remove.mutate(deleting.id)}
      />
      <ConfirmDialog
        open={!!confirm}
        onOpenChange={(o) => !o && setConfirm(null)}
        destructive={confirm?.to === "deactivate"}
        title={confirm?.to === "deactivate" ? `Deactivate this ${singular}?` : `Activate this ${singular}?`}
        description={
          confirm?.to === "deactivate"
            ? "It will no longer be available for new assignments. Existing records are kept. You can reactivate it later."
            : "It will become available again."
        }
        confirmLabel={confirm?.to === "deactivate" ? "Deactivate" : "Activate"}
        loading={toggle.isPending}
        confirmDisabled={deactivating && (deps.isLoading || deps.isError || hasBlockers(deps.data))}
        onConfirm={() => confirm && toggle.mutate({ id: confirm.row.id, to: confirm.to })}
      >
        {deactivating && <ImpactPanel impact={deps.data} loading={deps.isLoading} error={deps.error} />}
      </ConfirmDialog>
      {config.historyEntity && history && (
        <AuditHistoryDialog
          open
          onOpenChange={(o) => !o && setHistory(null)}
          title={String(history.name ?? history.title ?? history.label ?? singular)}
          entityType={config.historyEntity}
          entityId={history.id}
        />
      )}
    </div>
  );
}

export { StatusBadge };
