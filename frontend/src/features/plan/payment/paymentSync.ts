import { useEffect, useState } from "react";
import type { QueryClient } from "@tanstack/react-query";
import { useAuth } from "@/stores/authStore";

/**
 * Keeps several open tabs of the same browser in step while a payment is made. It carries only a phase
 * name, never an amount, an id or any payment detail. The server stays the source of truth: a tab that
 * hears "changed" simply asks it again.
 */
type Phase = "busy" | "idle" | "changed";
interface Message {
  phase: Phase;
  at: number;
  from: string;
}

const CHANNEL = "lms-plan-payments";
const TAB_ID = Math.random().toString(36).slice(2);
const BUSY_FOR_MS = 2 * 60 * 1000;

function channel(): BroadcastChannel | null {
  return typeof BroadcastChannel === "undefined" ? null : new BroadcastChannel(CHANNEL);
}

export function announce(phase: Phase) {
  const c = channel();
  if (!c) return;
  c.postMessage({ phase, at: Date.now(), from: TAB_ID } satisfies Message);
  c.close();
}

/** True while ANOTHER tab of this browser is starting, making or confirming a payment. */
export function useOtherTabPaying(): boolean {
  const [busyUntil, setBusyUntil] = useState(0);
  const [, tick] = useState(0);
  useEffect(() => {
    const c = channel();
    if (!c) return;
    c.onmessage = (e: MessageEvent<Message>) => {
      if (e.data.from === TAB_ID) return;
      setBusyUntil(e.data.phase === "busy" ? Date.now() + BUSY_FOR_MS : 0);
    };
    const t = setInterval(() => tick((n) => n + 1), 15_000);
    return () => {
      clearInterval(t);
      c.close();
    };
  }, []);
  return busyUntil > Date.now();
}

const PLAN_KEYS = [["/plan/overview"], ["/plan/invoices"], ["/plan/payments/pending"]];

/**
 * A payment just changed the plan (or may have): reload the plan screens AND the session's plan data
 * (the red or amber banner and the read-only restrictions come from it, not from /plan/overview). The
 * server copy follows the confirmation by a moment, so the session is re-read until it differs.
 */
export function syncPlanState(qc: QueryClient) {
  for (const key of PLAN_KEYS) void qc.invalidateQueries({ queryKey: key });
  void useAuth.getState().refreshEntitlements("current");
}

/** Refresh plan, billing and pending-payment data here when ANY tab says a payment changed. */
export function useRefreshOnPaymentChange(qc: QueryClient) {
  useEffect(() => {
    const c = channel();
    if (!c) return;
    c.onmessage = (e: MessageEvent<Message>) => {
      if (e.data.from === TAB_ID || e.data.phase === "busy") return;
      syncPlanState(qc);
    };
    return () => c.close();
  }, [qc]);
}
