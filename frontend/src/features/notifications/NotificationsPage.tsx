import { CheckCheck, ChevronLeft, ChevronRight, X } from "lucide-react";
import * as React from "react";
import { useNavigate } from "react-router-dom";
import { PageHeader } from "@/components/app/Common";
import { EmptyState, ErrorState } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import {
  CATEGORY, CategoryIcon, destination, priorityRing, relativeTime, useIsStudent, useNotificationActions, useNotifications, useUnread,
  type Category,
} from "@/features/notifications/notificationsShared";
import { cn } from "@/lib/utils";

const PAGE_SIZE = 20;

/** Full notification centre (student and staff portals share it; destinations differ by portal). */
export function NotificationsPage() {
  const student = useIsStudent();
  const navigate = useNavigate();
  const [category, setCategory] = React.useState<Category | undefined>();
  const [unreadOnly, setUnreadOnly] = React.useState(false);
  const [page, setPage] = React.useState(1);
  const q = useNotifications({ category, unread: unreadOnly, page, pageSize: PAGE_SIZE }, { poll: true });
  const unread = useUnread();
  const { read, readAll, dismiss } = useNotificationActions();
  const total = q.data?.total ?? 0;
  const pages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  const cats = (Object.keys(CATEGORY) as Category[]).filter((c) => c !== "staff" || !student);
  const pick = (c?: Category) => { setCategory(c); setPage(1); };

  return (
    <div className="space-y-4">
      <PageHeader
        title="Notifications"
        description="Updates about your courses, assignments and results."
        actions={[
          <Button key="all" variant="outline" size="sm" disabled={(unread.data?.count ?? 0) === 0 || readAll.isPending} onClick={() => readAll.mutate(category)}>
            <CheckCheck /> Mark {category ? CATEGORY[category].label.toLowerCase() : "all"} as read
          </Button>,
        ]}
      />
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border">
        <div role="tablist" aria-label="Notification category" className="flex flex-wrap gap-1">
          {[undefined, ...cats].map((c) => {
            const active = c === category;
            const n = c ? unread.data?.byCategory[c] ?? 0 : unread.data?.count ?? 0;
            return (
              <button
                key={c ?? "all"} role="tab" type="button" aria-selected={active} onClick={() => pick(c)}
                className={cn("-mb-px flex items-center gap-1.5 border-b-2 px-3 py-2 text-sm font-medium", active ? "border-primary text-foreground" : "border-transparent text-muted-foreground hover:text-foreground")}
              >
                {c ? CATEGORY[c].label : "All"}
                {n > 0 && <span className="rounded-full bg-accent px-1.5 text-xs tabular-nums text-accent-foreground">{n}</span>}
              </button>
            );
          })}
        </div>
        <label className="flex items-center gap-2 pb-2 text-sm">
          <input type="checkbox" className="size-4 accent-primary" checked={unreadOnly} onChange={(e) => { setUnreadOnly(e.target.checked); setPage(1); }} /> Unread only
        </label>
      </div>

      {q.isError ? (
        <ErrorState error={q.error} onRetry={() => q.refetch()} />
      ) : q.isLoading ? (
        <div className="space-y-2" aria-busy>{[0, 1, 2, 3, 4].map((i) => <Skeleton key={i} className="h-14 w-full" />)}</div>
      ) : (q.data?.items ?? []).length === 0 ? (
        <EmptyState title={unreadOnly ? "No unread notifications" : "No notifications"} description="New course, assignment and result updates will appear here." />
      ) : (
        <ul className="divide-y divide-border overflow-hidden rounded-lg border border-border bg-card shadow-sm">
          {q.data!.items.map((n) => {
            const Icon = CategoryIcon(n.category);
            const to = destination(n, student);
            const open = () => { if (!n.read) read.mutate(n.id); if (to) navigate(to); };
            return (
              <li key={n.id} className={cn("flex items-start gap-3 px-4 py-3", priorityRing(n.priority), !n.read && "bg-accent/30")}>
                <Icon className="mt-0.5 size-4 shrink-0 text-primary" aria-hidden />
                <button type="button" onClick={open} disabled={!to && n.read} className="min-w-0 flex-1 text-left focus-visible:outline-2 focus-visible:outline-ring">
                  <span className="flex flex-wrap items-center gap-2">
                    <span className={cn("text-sm", !n.read ? "font-semibold" : "font-medium")}>{n.title}</span>
                    {n.priority === "high" && <Badge variant="warning">Important</Badge>}
                    {!n.read && <span aria-label="Unread" className="size-2 rounded-full bg-primary" />}
                  </span>
                  {n.body && <span className="mt-0.5 block text-sm text-muted-foreground">{n.body}</span>}
                  <span className="mt-0.5 block text-xs text-muted-foreground">{CATEGORY[n.category]?.label} · {relativeTime(n.createdAt)}</span>
                </button>
                <div className="flex shrink-0 items-center gap-1">
                  {!n.read && <Button variant="ghost" size="sm" onClick={() => read.mutate(n.id)}>Mark read</Button>}
                  <Button variant="ghost" size="icon" aria-label={`Dismiss ${n.title}`} onClick={() => dismiss.mutate(n.id)}><X /></Button>
                </div>
              </li>
            );
          })}
        </ul>
      )}

      {total > PAGE_SIZE && (
        <nav className="flex items-center justify-between text-sm text-muted-foreground" aria-label="Pagination">
          <span>Page {page} of {pages} · {total} notifications</span>
          <span className="flex gap-1.5">
            <Button variant="outline" size="icon" aria-label="Previous page" disabled={page <= 1} onClick={() => setPage(page - 1)}><ChevronLeft /></Button>
            <Button variant="outline" size="icon" aria-label="Next page" disabled={page >= pages} onClick={() => setPage(page + 1)}><ChevronRight /></Button>
          </span>
        </nav>
      )}
    </div>
  );
}
