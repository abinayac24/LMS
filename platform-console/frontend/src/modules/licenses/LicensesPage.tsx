// License Management: organizations that HAVE a License Key (one is issued with the first plan).
// Viewing needs `license.view`; the server enforces it again.
import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router";

import { listLicenses, type LicenseStatus } from "@/api/platform";
import { PageHeader } from "@/components/shared/PageHeader";
import { EmptyState, ErrorState, LoadingState } from "@/components/shared/States";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Badge,
  Card,
  NativeSelect,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/primitives";
import { formatDate } from "@/lib/format";
import { STATUS_LABEL, STATUS_TONE } from "@/modules/licenses/status";

export const LICENSES_KEY = ["platform", "licenses"] as const;
const PAGE_SIZE = 25;

// A date with its time below it, to the second (terms and grace can be only seconds long).
function Stamp({ value }: { value: string }) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return <>—</>;
  }
  return (
    <span className="inline-block tabular-nums">
      <span className="block">{formatDate(value)}</span>
      <span className="block text-xs text-muted-foreground">
        {date.toLocaleTimeString(undefined, {
          hour: "2-digit",
          minute: "2-digit",
          second: "2-digit",
          hour12: false,
        })}
      </span>
    </span>
  );
}

export function LicensesPage() {
  const [status, setStatus] = useState<LicenseStatus | "">("");
  const [expiring, setExpiring] = useState(false);
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);

  const query = useQuery({
    queryKey: [...LICENSES_KEY, status, expiring, search, page],
    queryFn: () =>
      listLicenses({
        status: status || undefined,
        expiring_days: expiring ? 30 : undefined,
        search: search.trim() || undefined,
        page,
        page_size: PAGE_SIZE,
      }),
    refetchInterval: 60_000,
  });
  const pages = query.data ? Math.max(1, Math.ceil(query.data.total / PAGE_SIZE)) : 1;
  const filtered = status !== "" || expiring || search.trim() !== "";

  return (
    <div className="space-y-6">
      <PageHeader
        title="License Management"
        description="Every organization with a License Key. A key is issued with an organization's first plan and stays the same through upgrades, downgrades and renewals."
      />
      <div className="flex flex-wrap items-end gap-3">
        <div className="min-w-56 flex-1">
          <label htmlFor="license-search" className="mb-1 block text-sm text-muted-foreground">
            Search
          </label>
          <Input
            id="license-search"
            placeholder="Institution name or license key"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
          />
        </div>
        <div>
          <label htmlFor="license-status" className="mb-1 block text-sm text-muted-foreground">
            Status
          </label>
          <NativeSelect
            id="license-status"
            value={status}
            onChange={(e) => {
              setStatus(e.target.value as LicenseStatus | "");
              setPage(1);
            }}
          >
            <option value="">All statuses</option>
            {(Object.keys(STATUS_LABEL) as LicenseStatus[]).map((s) => (
              <option key={s} value={s}>
                {STATUS_LABEL[s]}
              </option>
            ))}
          </NativeSelect>
        </div>
        <Button
          variant={expiring ? "default" : "outline"}
          aria-pressed={expiring}
          onClick={() => {
            setExpiring((v) => !v);
            setPage(1);
          }}
        >
          Expiring in 30 days
        </Button>
      </div>

      {query.isPending ? (
        <LoadingState label="Loading licenses…" rows={4} />
      ) : query.isError ? (
        <ErrorState error={query.error} onRetry={() => void query.refetch()} />
      ) : query.data.items.length === 0 ? (
        <EmptyState
          title={filtered ? "No licenses match" : "No organizations have a license yet"}
          description={
            filtered
              ? "Change or clear the filters."
              : "A key is issued when an organization is created with a plan, or gets its first plan."
          }
        />
      ) : (
        <Card>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Institution</TableHead>
                <TableHead>License key</TableHead>
                <TableHead>Plan</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Expires</TableHead>
                <TableHead>Grace ends</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {query.data.items.map((item) => (
                <TableRow key={item.organization_id}>
                  <TableCell>
                    <Link
                      className="font-medium underline-offset-2 hover:underline"
                      to={`/licenses/${item.organization_id}`}
                    >
                      {item.organization_name ?? "Institution"}
                    </Link>
                  </TableCell>
                  <TableCell>
                    <code className="text-xs">{item.license_key_masked}</code>
                  </TableCell>
                  <TableCell>{item.plan_name}</TableCell>
                  <TableCell>
                    <Badge tone={STATUS_TONE[item.status]}>{STATUS_LABEL[item.status]}</Badge>
                  </TableCell>
                  <TableCell>
                    {item.term_end ? <Stamp value={item.term_end} /> : "No end date"}
                    {item.status === "active" &&
                    item.days_left != null &&
                    item.days_left >= 0 &&
                    item.days_left <= 30 ? (
                      <Badge tone="warning" className="ml-2">
                        {item.days_left === 0 ? "Ends today" : `${item.days_left}d left`}
                      </Badge>
                    ) : null}
                  </TableCell>
                  <TableCell>{item.grace_end ? <Stamp value={item.grace_end} /> : "—"}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </Card>
      )}

      {query.data && query.data.total > PAGE_SIZE ? (
        <div className="flex items-center justify-end gap-2 text-sm">
          <span className="text-muted-foreground">
            Page {page} of {pages} · {query.data.total} licenses
          </span>
          <Button
            size="sm"
            variant="outline"
            disabled={page <= 1}
            onClick={() => setPage(page - 1)}
          >
            Previous
          </Button>
          <Button
            size="sm"
            variant="outline"
            disabled={page >= pages}
            onClick={() => setPage(page + 1)}
          >
            Next
          </Button>
        </div>
      ) : null}
    </div>
  );
}
