import { Bell, CheckCheck } from "lucide-react";
import * as React from "react";
import { useNavigate } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from "@/components/ui/dropdown-menu";
import { Skeleton } from "@/components/ui/skeleton";
import {
  CategoryIcon, destination, priorityRing, relativeTime, useIsStudent, useNotificationActions, useNotifications, useUnread,
  type AppNotification,
} from "@/features/notifications/notificationsShared";
import { cn } from "@/lib/utils";

/** Header bell: unread badge (polled), the six most recent notices, mark-all-read, link to the page. */
export function NotificationBell() {
  const student = useIsStudent();
  const navigate = useNavigate();
  const [open, setOpen] = React.useState(false);
  const unread = useUnread();
  const list = useNotifications({ pageSize: 6 }, { enabled: open, poll: open });
  const { read, readAll } = useNotificationActions();
  const count = unread.data?.count ?? 0;
  const page = student ? "/student/notifications" : "/app/notifications";

  const openItem = (n: AppNotification) => {
    if (!n.read) read.mutate(n.id);
    navigate(destination(n, student) ?? page);
  };

  return (
    <DropdownMenu open={open} onOpenChange={setOpen}>
      <DropdownMenuTrigger asChild>
        <Button variant="ghost" size="icon" className="relative" aria-label={count > 0 ? `Notifications, ${count} unread` : "Notifications"}>
          <Bell />
          {count > 0 && (
            <span aria-hidden className="absolute right-1 top-1 flex min-w-4 items-center justify-center rounded-full bg-danger px-1 text-[10px] font-semibold leading-4 text-white">
              {count > 99 ? "99+" : count}
            </span>
          )}
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-[22rem] max-w-[calc(100vw-1rem)] p-0">
        <div className="flex items-center justify-between border-b border-border px-3 py-2">
          <p className="text-sm font-semibold">Notifications</p>
          <Button variant="ghost" size="sm" disabled={count === 0 || readAll.isPending} onClick={() => readAll.mutate(undefined)}>
            <CheckCheck /> Mark all read
          </Button>
        </div>
        <div className="max-h-96 overflow-y-auto">
          {list.isLoading ? (
            <div className="space-y-2 p-3" aria-busy>{[0, 1, 2].map((i) => <Skeleton key={i} className="h-10 w-full" />)}</div>
          ) : list.isError ? (
            <p className="px-3 py-6 text-center text-sm text-muted-foreground">Could not load notifications.</p>
          ) : (list.data?.items ?? []).length === 0 ? (
            <p className="px-3 py-8 text-center text-sm text-muted-foreground">You are all caught up.</p>
          ) : (
            list.data!.items.map((n) => {
              const Icon = CategoryIcon(n.category);
              return (
                <DropdownMenuItem key={n.id} onSelect={() => openItem(n)} className={cn("items-start gap-2.5 rounded-none px-3 py-2", priorityRing(n.priority), !n.read && "bg-accent/40")}>
                  <Icon className="mt-0.5 size-4 shrink-0 text-primary" aria-hidden />
                  <span className="min-w-0 flex-1">
                    <span className={cn("block truncate text-sm", !n.read && "font-semibold")}>{n.title}</span>
                    {n.body && <span className="block truncate text-xs text-muted-foreground">{n.body}</span>}
                    <span className="block text-xs text-muted-foreground">{relativeTime(n.createdAt)}</span>
                  </span>
                  {!n.read && <span aria-label="Unread" className="mt-1.5 size-2 shrink-0 rounded-full bg-primary" />}
                </DropdownMenuItem>
              );
            })
          )}
        </div>
        <div className="border-t border-border p-1">
          <DropdownMenuItem onSelect={() => navigate(page)} className="justify-center text-sm font-medium text-primary">View all notifications</DropdownMenuItem>
        </div>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
