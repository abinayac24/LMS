// Toast notifications on Radix Toast (announced to screen readers through a live region; F8 moves
// focus to the toast viewport). `useNotify()` is the only API pages use.
import { CircleCheck, Info, TriangleAlert, X } from "lucide-react";
import { Toast as ToastPrimitive } from "radix-ui";
import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from "react";

import { cn } from "@/lib/utils";

export type NotificationTone = "success" | "error" | "info";

export interface Notification {
  title: string;
  description?: string;
  tone?: NotificationTone;
}

interface QueuedNotification extends Required<Pick<Notification, "title" | "tone">> {
  id: number;
  description?: string;
}

const NotifyContext = createContext<((notification: Notification) => void) | null>(null);

const TONE_STYLE: Record<NotificationTone, string> = {
  success: "border-success/40",
  error: "border-danger/40",
  info: "border-info/40",
};

const TONE_ICON = {
  success: <CircleCheck className="size-4 text-success" aria-hidden="true" />,
  error: <TriangleAlert className="size-4 text-danger" aria-hidden="true" />,
  info: <Info className="size-4 text-info" aria-hidden="true" />,
};

let nextId = 1;

export function NotificationsProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<QueuedNotification[]>([]);

  const notify = useCallback((notification: Notification) => {
    const item: QueuedNotification = {
      id: nextId++,
      title: notification.title,
      tone: notification.tone ?? "success",
      ...(notification.description ? { description: notification.description } : {}),
    };
    setItems((current) => [...current.slice(-3), item]);
  }, []);

  const value = useMemo(() => notify, [notify]);

  return (
    <NotifyContext.Provider value={value}>
      <ToastPrimitive.Provider swipeDirection="right" duration={6000}>
        {children}
        {items.map((item) => (
          <ToastPrimitive.Root
            key={item.id}
            type={item.tone === "error" ? "foreground" : "background"}
            onOpenChange={(open) => {
              if (!open) {
                setItems((current) => current.filter((other) => other.id !== item.id));
              }
            }}
            className={cn(
              "flex items-start gap-3 rounded-md border bg-card p-4 shadow-md",
              TONE_STYLE[item.tone],
            )}
          >
            {TONE_ICON[item.tone]}
            <div className="flex-1">
              <ToastPrimitive.Title className="text-sm font-medium">
                {item.title}
              </ToastPrimitive.Title>
              {item.description ? (
                <ToastPrimitive.Description className="mt-1 text-sm text-muted-foreground">
                  {item.description}
                </ToastPrimitive.Description>
              ) : null}
            </div>
            <ToastPrimitive.Close
              className="rounded-sm text-muted-foreground hover:text-foreground focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
              aria-label="Dismiss notification"
            >
              <X className="size-4" aria-hidden="true" />
            </ToastPrimitive.Close>
          </ToastPrimitive.Root>
        ))}
        <ToastPrimitive.Viewport className="fixed right-0 bottom-0 z-[60] flex w-full max-w-sm flex-col gap-2 p-4 outline-none" />
      </ToastPrimitive.Provider>
    </NotifyContext.Provider>
  );
}

export function useNotify(): (notification: Notification) => void {
  const notify = useContext(NotifyContext);
  if (!notify) {
    throw new Error("useNotify must be used inside NotificationsProvider");
  }
  return notify;
}
