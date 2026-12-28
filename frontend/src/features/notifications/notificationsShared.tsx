import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BookOpen, Bell, ClipboardCheck, Megaphone, Users, type LucideIcon } from "lucide-react";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils";
import { useAuth } from "@/stores/authStore";

export type Category = "learning" | "assignments" | "announcements" | "staff";

export interface AppNotification {
  id: string;
  category: Category;
  kind: string;
  title: string;
  body: string;
  priority: "low" | "normal" | "high";
  resourceType?: string | null;
  resourceId?: string | null;
  courseId?: string | null;
  read: boolean;
  createdAt: string;
}

export const CATEGORY: Record<Category, { label: string; icon: LucideIcon }> = {
  learning: { label: "Learning", icon: BookOpen },
  assignments: { label: "Assignments", icon: ClipboardCheck },
  announcements: { label: "Announcements", icon: Megaphone },
  staff: { label: "Staff", icon: Users },
};
export const CategoryIcon = (c: string): LucideIcon => CATEGORY[c as Category]?.icon ?? Bell;

/** Where a notification leads. The destination page re-checks access, so a stale link is a 404. */
export function destination(n: AppNotification, student: boolean): string | null {
  const { resourceType: t, resourceId: id, courseId: c } = n;
  if (!t || !id) return null;
  if (student) {
    if (t === "assignment") return `/student/assignments/${id}`;
    if (t === "assessment") return `/student/assessments/${id}`;
    if (t === "assessment_attempt") return `/student/assessments/attempt/${id}/result`;
    if (t === "course") return `/student/learning/${id}`;
    if (t === "lesson" && c) return `/student/learning/${c}/lessons/${id}`;
    return null;
  }
  if (!c) return null;
  if (t === "submission_review") return `/app/lms/courses/${c}/assignments/${id}/submissions`;
  if (t === "assessment") return `/app/lms/courses/${c}/assessments/${id}`;
  if (t === "assignment") return `/app/lms/courses/${c}/assignments`;
  if (t === "course" || t === "lesson") return `/app/lms/courses/${c}/content`;
  return null;
}

const UNITS: [Intl.RelativeTimeFormatUnit, number][] = [["day", 86_400], ["hour", 3_600], ["minute", 60]];
export function relativeTime(iso: string, now = Date.now()): string {
  const diff = Math.round((new Date(iso).getTime() - now) / 1000);
  if (Math.abs(diff) < 60) return "just now";
  const rtf = new Intl.RelativeTimeFormat(undefined, { numeric: "auto" });
  for (const [unit, secs] of UNITS) if (Math.abs(diff) >= secs) return Math.abs(diff) > 7 * 86_400 ? new Date(iso).toLocaleDateString(undefined, { day: "numeric", month: "short" }) : rtf.format(Math.round(diff / secs), unit);
  return "just now";
}

export const useIsStudent = () => useAuth((s) => s.session?.user.userType === "student");

interface Unread { count: number; byCategory: Record<string, number> }

/** Unread badge: polled and refreshed on focus/reconnect, so it updates without a page reload. */
export function useUnread() {
  return useQuery({
    queryKey: ["notifications", "unread"],
    queryFn: async () => (await api.get<Unread>("/notifications/unread-count")).data,
    refetchInterval: 30_000,
    refetchOnWindowFocus: true,
    refetchOnReconnect: true,
    retry: 1,
  });
}

export function useNotifications(params: { category?: string; unread?: boolean; page?: number; pageSize?: number }, opts?: { enabled?: boolean; poll?: boolean }) {
  return useQuery({
    queryKey: ["notifications", "list", params],
    enabled: opts?.enabled ?? true,
    placeholderData: keepPreviousData,
    refetchInterval: opts?.poll ? 30_000 : false,
    refetchOnWindowFocus: true,
    queryFn: async () => {
      const r = await api.get<AppNotification[]>("/notifications", {
        category: params.category, unread: params.unread ? "true" : undefined, page: params.page ?? 1, pageSize: params.pageSize ?? 20,
      });
      return { items: r.data, total: Number((r.meta as { total?: number }).total ?? 0) };
    },
  });
}

export function useNotificationActions() {
  const qc = useQueryClient();
  const refresh = () => qc.invalidateQueries({ queryKey: ["notifications"] });
  return {
    read: useMutation({ mutationFn: (id: string) => api.post(`/notifications/${id}/read`), onSuccess: refresh }),
    readAll: useMutation({ mutationFn: (category?: string) => api.post(`/notifications/read-all${category ? `?category=${category}` : ""}`), onSuccess: refresh }),
    dismiss: useMutation({ mutationFn: (id: string) => api.del(`/notifications/${id}`), onSuccess: refresh }),
  };
}

export const priorityRing = (p: AppNotification["priority"]) => cn(p === "high" && "border-l-2 border-l-warning");
