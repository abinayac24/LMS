import * as React from "react";
import { api } from "@/lib/api";

/** Browser-only proctoring. The browser REPORTS; the SERVER counts violations and ends the attempt. */
export interface ProctorConfig {
  enabled?: boolean;
  fullscreen?: boolean;
  blockClipboard?: boolean;
  blockContextMenu?: boolean;
  detectTabSwitch?: boolean;
  maxViolations?: number;
}

interface ProctorState {
  status: string;
  enabled: boolean;
  violationCount: number;
  maxViolations: number;
  newViolations: number;
  terminated: boolean;
  sessionConflict: boolean;
}

interface QueuedEvent { kind: string; clientAt: string; detail?: Record<string, string | number | boolean> }

export interface ProctorWarning { n: number; message: string }

const HEARTBEAT_MS = 20_000;
const MAX_QUEUE = 200;

const MESSAGE: Record<string, string> = {
  tab_hidden: "You left the test tab or window.",
  window_blur: "You left the test tab or window.",
  fullscreen_exit: "You left full-screen mode.",
  copy: "Copying is not allowed in this test.",
  cut: "Cutting is not allowed in this test.",
  paste: "Pasting is not allowed in this test.",
  context_menu: "The right-click menu is turned off in this test.",
};

export function useProctor(opts: {
  attemptId: string;
  config: ProctorConfig;
  /** false until the paper is loaded and the attempt is running. */
  active: boolean;
  /** Called before events are sent so the last typed answers reach the server first. */
  beforeSend?: () => Promise<unknown>;
  /** The server ended the attempt (violation limit reached, or it was already over). */
  onEnded: () => void;
}) {
  const { attemptId, config, active, onEnded } = opts;
  const enabled = !!config.enabled && active;
  const [violations, setViolations] = React.useState(0);
  const [warning, setWarning] = React.useState<ProctorWarning | null>(null);
  const [conflict, setConflict] = React.useState(false);
  const [inFullscreen, setInFullscreen] = React.useState(() => !!document.fullscreenElement);
  const [online, setOnline] = React.useState(() => navigator.onLine);

  const session = React.useRef<string>("");
  if (!session.current) session.current = crypto.randomUUID();
  const queue = React.useRef<QueuedEvent[]>([]);
  const claim = React.useRef(true);
  const sending = React.useRef(false);
  const stopped = React.useRef(false);
  const lastKinds = React.useRef<string[]>([]);
  const cfg = React.useRef(config);
  cfg.current = config;
  const beforeSend = React.useRef(opts.beforeSend);
  beforeSend.current = opts.beforeSend;
  const ended = React.useRef(onEnded);
  ended.current = onEnded;

  const send = React.useCallback(async () => {
    if (sending.current || stopped.current) return;
    sending.current = true;
    const batch = queue.current.splice(0, 50);
    try {
      if (batch.length) await beforeSend.current?.();
      const { data } = await api.post<ProctorState>(`/learn/attempts/${attemptId}/events`, {
        sessionId: session.current,
        claim: claim.current,
        events: batch,
      });
      claim.current = false;
      setViolations(data.violationCount);
      if (data.sessionConflict) { stopped.current = true; setConflict(true); return; }
      if (data.newViolations > 0) {
        const kind = batch.map((b) => b.kind).find((k) => MESSAGE[k]) ?? lastKinds.current[0] ?? "";
        setWarning({ n: data.violationCount, message: MESSAGE[kind] ?? "That action is not allowed in this test." });
      }
      if (data.terminated || data.status !== "in_progress") { stopped.current = true; ended.current(); }
    } catch {
      queue.current = [...batch, ...queue.current].slice(0, MAX_QUEUE); // offline: try again on the next beat
    } finally {
      sending.current = false;
    }
  }, [attemptId]);

  const report = React.useCallback((kind: string, detail?: QueuedEvent["detail"]) => {
    if (stopped.current) return;
    lastKinds.current = [kind, ...lastKinds.current].slice(0, 3);
    queue.current.push({ kind, clientAt: new Date().toISOString(), detail });
    if (queue.current.length > MAX_QUEUE) queue.current.shift();
    void send();
  }, [send]);

  React.useEffect(() => {
    if (!enabled) return;
    stopped.current = false;
    const c = cfg.current;
    const on = (t: Document | Window, e: string, h: (ev: Event) => void) => {
      t.addEventListener(e, h);
      return () => t.removeEventListener(e, h);
    };
    const offs: (() => void)[] = [];

    offs.push(on(window, "online", () => { setOnline(true); report("connection_restored"); }));
    offs.push(on(window, "offline", () => { setOnline(false); report("connection_lost"); }));
    if (c.detectTabSwitch) {
      offs.push(on(document, "visibilitychange", () => report(document.hidden ? "tab_hidden" : "tab_visible")));
      offs.push(on(window, "blur", () => { if (!document.hidden) report("window_blur"); }));
      offs.push(on(window, "focus", () => report("window_focus")));
    }
    if (c.fullscreen) {
      offs.push(on(document, "fullscreenchange", () => {
        const full = !!document.fullscreenElement;
        setInFullscreen(full);
        report(full ? "fullscreen_enter" : "fullscreen_exit");
      }));
    }
    if (c.blockClipboard) {
      for (const k of ["copy", "cut", "paste"] as const) offs.push(on(document, k, (e) => { e.preventDefault(); report(k); }));
    }
    if (c.blockContextMenu) {
      offs.push(on(document, "contextmenu", (e) => { e.preventDefault(); report("context_menu"); }));
    }

    void send(); // claims the attempt for this tab and shows the current count
    const beat = window.setInterval(() => void send(), HEARTBEAT_MS);
    return () => {
      offs.forEach((f) => f());
      window.clearInterval(beat);
      stopped.current = true;
      if (document.fullscreenElement) void document.exitFullscreen().catch(() => undefined);
    };
  }, [enabled, report, send]);

  const enterFullscreen = React.useCallback(async () => {
    try { await document.documentElement.requestFullscreen(); } catch { /* the browser refused; the overlay stays */ }
  }, []);

  /** Another tab owns the attempt; this one takes it back (the other tab is then told to stop). */
  const takeBack = React.useCallback(() => {
    stopped.current = false;
    claim.current = true;
    setConflict(false);
    void send();
  }, [send]);

  return {
    enabled,
    violations,
    max: config.maxViolations ?? 3,
    warning,
    dismissWarning: () => setWarning(null),
    conflict,
    takeBack,
    online,
    needFullscreen: enabled && !!config.fullscreen && !inFullscreen,
    enterFullscreen,
  };
}
