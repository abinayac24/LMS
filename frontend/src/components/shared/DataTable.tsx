// The server-side data table (spec 12.3): paging, sorting, filters and search are all done by the
// server and kept in the URL (so a view can be bookmarked, shared and survives back/forward).
// Only allow-listed sort fields and filters are offered; the server rejects anything else anyway.
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import {
  ArrowDown,
  ArrowUp,
  ArrowUpDown,
  ChevronLeft,
  ChevronRight,
  Ellipsis,
  Search,
} from "lucide-react";
import { useState, type FormEvent, type ReactNode } from "react";
import { useSearchParams } from "react-router";

import type { Page } from "@/api/client";
import type { QueryParams } from "@/api/platform";
import { EmptyState, ErrorState, LoadingState } from "@/components/shared/States";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Card,
  NativeSelect,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/primitives";
import { cn } from "@/lib/utils";

export interface Column<T> {
  id: string;
  header: string;
  cell: (row: T) => ReactNode;
  // The server sort field; only set for allow-listed fields.
  sortField?: string;
  className?: string;
}

export interface FilterDefinition {
  param: string;
  label: string;
  options: ReadonlyArray<{ value: string; label: string }>;
}

export interface RowAction {
  label: string;
  onSelect: () => void;
  destructive?: boolean;
}

interface DataTableProps<T> {
  // A stable key for this list; the URL parameters are appended to it.
  queryKey: readonly unknown[];
  fetchPage: (params: QueryParams) => Promise<Page<T>>;
  columns: ReadonlyArray<Column<T>>;
  rowKey: (row: T) => string;
  caption: string;
  search?: { param: string; label: string; placeholder?: string; minLength?: number };
  filters?: readonly FilterDefinition[];
  defaultSort: { field: string; order: "asc" | "desc" };
  rowActions?: (row: T) => RowAction[];
  emptyTitle: string;
  emptyDescription?: string;
  pageSize?: number;
  // Fixed parameters always sent (e.g. scope=platform), never shown as filters.
  fixedParams?: QueryParams;
}

function SortIcon({ active, order }: { active: boolean; order: "asc" | "desc" }) {
  if (!active) {
    return <ArrowUpDown className="size-3.5 opacity-50" aria-hidden="true" />;
  }
  return order === "asc" ? (
    <ArrowUp className="size-3.5" aria-hidden="true" />
  ) : (
    <ArrowDown className="size-3.5" aria-hidden="true" />
  );
}

export function DataTable<T>({
  queryKey,
  fetchPage,
  columns,
  rowKey,
  caption,
  search,
  filters = [],
  defaultSort,
  rowActions,
  emptyTitle,
  emptyDescription,
  pageSize = 20,
  fixedParams = {},
}: DataTableProps<T>) {
  const [searchParams, setSearchParams] = useSearchParams();
  const page = Math.max(1, Number(searchParams.get("page") ?? "1") || 1);
  const sortField = searchParams.get("sort_by") ?? defaultSort.field;
  const sortOrder =
    (searchParams.get("sort_order") ?? defaultSort.order) === "asc" ? "asc" : "desc";
  const searchValue = search ? (searchParams.get(search.param) ?? "") : "";
  const [draft, setDraft] = useState(searchValue);
  const [searchError, setSearchError] = useState<string | null>(null);

  const params: QueryParams = {
    ...fixedParams,
    page,
    page_size: pageSize,
    sort_by: sortField,
    sort_order: sortOrder,
  };
  for (const filter of filters) {
    params[filter.param] = searchParams.get(filter.param) ?? undefined;
  }
  if (search && searchValue) {
    params[search.param] = searchValue;
  }

  const query = useQuery({
    queryKey: [...queryKey, params],
    queryFn: () => fetchPage(params),
    placeholderData: keepPreviousData,
  });

  function update(changes: Record<string, string | null>, resetPage = true) {
    setSearchParams(
      (current) => {
        const next = new URLSearchParams(current);
        for (const [key, value] of Object.entries(changes)) {
          if (value === null || value === "") {
            next.delete(key);
          } else {
            next.set(key, value);
          }
        }
        if (resetPage) {
          next.delete("page");
        }
        return next;
      },
      { replace: false },
    );
  }

  function toggleSort(field: string) {
    const order = field === sortField && sortOrder === "asc" ? "desc" : "asc";
    update({ sort_by: field, sort_order: order });
  }

  function submitSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!search) {
      return;
    }
    const value = draft.trim();
    if (value && search.minLength && value.length < search.minLength) {
      setSearchError(`Enter at least ${search.minLength} characters.`);
      return;
    }
    setSearchError(null);
    update({ [search.param]: value || null });
  }

  const data = query.data;
  const totalPages = data?.meta.total_pages ?? 0;
  const hasActions = Boolean(rowActions);

  return (
    <Card>
      {search || filters.length ? (
        <div className="flex flex-col gap-3 border-b border-border p-3 md:flex-row md:items-end">
          {search ? (
            <form role="search" onSubmit={submitSearch} className="flex flex-1 items-end gap-2">
              <div className="flex-1 space-y-1">
                <Label htmlFor="table-search">{search.label}</Label>
                <Input
                  id="table-search"
                  type="search"
                  value={draft}
                  placeholder={search.placeholder}
                  aria-invalid={Boolean(searchError)}
                  aria-describedby={searchError ? "table-search-error" : undefined}
                  onChange={(event) => setDraft(event.target.value)}
                />
                {searchError ? (
                  <p id="table-search-error" className="text-xs text-danger">
                    {searchError}
                  </p>
                ) : null}
              </div>
              <Button type="submit" variant="outline">
                <Search className="size-4" aria-hidden="true" />
                Search
              </Button>
            </form>
          ) : null}
          {filters.map((filter) => (
            <div key={filter.param} className="space-y-1 md:w-48">
              <Label htmlFor={`filter-${filter.param}`}>{filter.label}</Label>
              <NativeSelect
                id={`filter-${filter.param}`}
                value={searchParams.get(filter.param) ?? ""}
                onChange={(event) => update({ [filter.param]: event.target.value || null })}
              >
                <option value="">All</option>
                {filter.options.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </NativeSelect>
            </div>
          ))}
        </div>
      ) : null}

      {query.isPending ? (
        <div className="p-4">
          <LoadingState label={`Loading ${caption.toLowerCase()}…`} />
        </div>
      ) : query.isError ? (
        <ErrorState error={query.error} onRetry={() => void query.refetch()} />
      ) : data && data.items.length === 0 ? (
        <EmptyState title={emptyTitle} description={emptyDescription} />
      ) : data ? (
        <Table aria-busy={query.isFetching}>
          <caption className="sr-only">{caption}</caption>
          <TableHeader>
            <tr>
              {columns.map((column) => {
                const active = column.sortField === sortField;
                return (
                  <TableHead
                    key={column.id}
                    className={column.className}
                    aria-sort={
                      column.sortField
                        ? active
                          ? sortOrder === "asc"
                            ? "ascending"
                            : "descending"
                          : "none"
                        : undefined
                    }
                  >
                    {column.sortField ? (
                      <button
                        type="button"
                        className="inline-flex items-center gap-1 rounded-sm uppercase hover:text-foreground focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
                        onClick={() => toggleSort(column.sortField as string)}
                      >
                        {column.header}
                        <SortIcon active={active} order={sortOrder} />
                        <span className="sr-only">
                          {active
                            ? `, sorted ${sortOrder === "asc" ? "ascending" : "descending"}`
                            : ", sortable"}
                        </span>
                      </button>
                    ) : (
                      column.header
                    )}
                  </TableHead>
                );
              })}
              {hasActions ? (
                <TableHead className="w-12">
                  <span className="sr-only">Actions</span>
                </TableHead>
              ) : null}
            </tr>
          </TableHeader>
          <TableBody>
            {data.items.map((row) => {
              const actions = rowActions?.(row) ?? [];
              return (
                <TableRow key={rowKey(row)}>
                  {columns.map((column) => (
                    <TableCell key={column.id} className={column.className}>
                      {column.cell(row)}
                    </TableCell>
                  ))}
                  {hasActions ? (
                    <TableCell className="text-right">
                      {actions.length ? (
                        <DropdownMenu>
                          <DropdownMenuTrigger asChild>
                            <Button variant="ghost" size="sm" aria-label="Row actions">
                              <Ellipsis className="size-4" aria-hidden="true" />
                            </Button>
                          </DropdownMenuTrigger>
                          <DropdownMenuContent align="end">
                            {actions.map((action) => (
                              <DropdownMenuItem
                                key={action.label}
                                variant={action.destructive ? "destructive" : "default"}
                                onSelect={action.onSelect}
                              >
                                {action.label}
                              </DropdownMenuItem>
                            ))}
                          </DropdownMenuContent>
                        </DropdownMenu>
                      ) : null}
                    </TableCell>
                  ) : null}
                </TableRow>
              );
            })}
          </TableBody>
        </Table>
      ) : null}

      {data && data.meta.total > 0 ? (
        <nav
          aria-label="Pagination"
          className={cn(
            "flex flex-col gap-2 border-t border-border p-3 text-sm sm:flex-row sm:items-center sm:justify-between",
          )}
        >
          <p className="text-muted-foreground">
            {data.meta.total} {data.meta.total === 1 ? "result" : "results"} · Page {data.meta.page}{" "}
            of {Math.max(totalPages, 1)}
          </p>
          <div className="flex gap-2">
            <Button
              variant="outline"
              size="sm"
              disabled={page <= 1}
              onClick={() => update({ page: String(page - 1) }, false)}
            >
              <ChevronLeft className="size-4" aria-hidden="true" />
              Previous
            </Button>
            <Button
              variant="outline"
              size="sm"
              disabled={page >= totalPages}
              onClick={() => update({ page: String(page + 1) }, false)}
            >
              Next
              <ChevronRight className="size-4" aria-hidden="true" />
            </Button>
          </div>
        </nav>
      ) : null}
    </Card>
  );
}
