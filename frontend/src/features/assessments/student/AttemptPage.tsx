import { Calculator as CalcIcon, ChevronLeft, ChevronRight, Flag, Loader2, Lock, Maximize, Send, ShieldAlert, Timer, WifiOff, CheckCircle2 } from "lucide-react";
import * as React from "react";
import { useNavigate, useParams } from "react-router-dom";
import { ErrorState } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog";
import { Input, Textarea } from "@/components/ui/form-controls";
import { Skeleton } from "@/components/ui/skeleton";
import { MarkdownView } from "@/features/lms/builder/MarkdownView";
import { api, ApiError } from "@/lib/api";
import { cn } from "@/lib/utils";
import { Calculator } from "./Calculator";
import { useProctor, type ProctorConfig } from "./useProctor";
import { fmtClock, isAnswered, type AnswerValue, type AttemptState, type LearnQuestion, type SavedAnswer } from "./studentTypes";

interface Pending { answer: AnswerValue; marked: boolean; seq: number }
type SaveState = "saved" | "saving" | "offline";

const storeKey = (id: string) => `lms.attempt.${id}`;
const BLANK = /_{3,}|\{\{\s*\d*\s*\}\}/g;

function readPending(id: string): Record<string, Pending> {
  try { return JSON.parse(localStorage.getItem(storeKey(id)) ?? "{}") as Record<string, Pending>; } catch { return {}; }
}

/** Show each blank as a numbered marker (raw ___ would be read as Markdown emphasis). */
function withBlankMarkers(stem: string): string {
  let n = 0;
  return stem.replace(BLANK, () => `**[${++n}]**`);
}

/** A countdown for one section or one question (the overall timer stays in the header). */
function TimerChip({ label, ms, urgentMs }: { label: string; ms: number; urgentMs: number }) {
  const urgent = ms <= urgentMs;
  return (
    <span
      role="timer" aria-live="off" aria-label={label}
      className={cn("inline-flex items-center gap-1.5 rounded-md border px-2.5 py-1 text-sm font-semibold tabular-nums", urgent ? "border-danger bg-danger-subtle text-danger-text" : "border-border bg-background")}
    >
      <Timer className="size-3.5" aria-hidden />
      <span className="text-xs font-medium text-muted-foreground">{label}</span> {fmtClock(ms)}
    </span>
  );
}

function QuestionBody({ q, value, onChange }: { q: LearnQuestion; value: AnswerValue; onChange: (v: AnswerValue) => void }) {
  if (q.qtype === "single_mcq" || q.qtype === "true_false" || q.qtype === "multi_mcq") {
    const multi = q.qtype === "multi_mcq";
    const chosen = value.choice ?? [];
    return (
      <fieldset className="space-y-2">
        <legend className="sr-only">{multi ? "Select all that apply" : "Select one answer"}</legend>
        {multi && <p className="text-xs text-muted-foreground">Select all that apply.</p>}
        {q.options.map((o) => {
          const on = chosen.includes(o.position);
          return (
            <label key={o.position} className={cn("flex cursor-pointer items-start gap-3 rounded-lg border p-3 text-sm transition-colors hover:bg-secondary/40 focus-within:outline-2 focus-within:outline-ring", on ? "border-primary bg-accent/50" : "border-border")}>
              {multi ? (
                <input type="checkbox" checked={on} onChange={(e) => onChange({ choice: e.target.checked ? [...chosen, o.position] : chosen.filter((x) => x !== o.position) })} className="mt-1 size-4 accent-[var(--primary)]" />
              ) : (
                <input type="radio" name={q.id} checked={on} onChange={() => onChange({ choice: [o.position] })} className="mt-1 size-4 accent-[var(--primary)]" />
              )}
              <span className="min-w-0 break-words">{o.text}</span>
            </label>
          );
        })}
        {!multi && chosen.length > 0 && (
          <button type="button" className="text-xs text-muted-foreground underline underline-offset-2" onClick={() => onChange({ choice: [] })}>Clear my answer</button>
        )}
      </fieldset>
    );
  }
  if (q.qtype === "fill_blank") {
    const blanks = value.blanks ?? [];
    return (
      <div className="grid gap-2 sm:grid-cols-2">
        {Array.from({ length: q.blankCount }, (_, i) => (
          <label key={i} className="space-y-1 text-sm">
            <span className="text-xs font-medium text-muted-foreground">Blank {i + 1}</span>
            <Input
              value={blanks[i] ?? ""}
              maxLength={300}
              autoComplete="off"
              onChange={(e) => {
                const next = Array.from({ length: q.blankCount }, (_, k) => blanks[k] ?? "");
                next[i] = e.target.value;
                onChange({ blanks: next });
              }}
            />
          </label>
        ))}
      </div>
    );
  }
  const long = q.qtype === "descriptive";
  return long ? (
    <Textarea rows={10} maxLength={20000} value={value.text ?? ""} placeholder="Type your answer…" onChange={(e) => onChange({ text: e.target.value })} aria-label="Your answer" />
  ) : (
    <Input value={value.text ?? ""} maxLength={300} placeholder="Type your answer…" autoComplete="off" onChange={(e) => onChange({ text: e.target.value })} aria-label="Your answer" />
  );
}

export function AttemptPage() {
  const { attemptId = "" } = useParams();
  const nav = useNavigate();
  const [attempt, setAttempt] = React.useState<AttemptState | null>(null);
  const [error, setError] = React.useState<unknown>(null);
  const [answers, setAnswers] = React.useState<Record<string, SavedAnswer>>({});
  const [index, setIndex] = React.useState(0);
  const [remaining, setRemaining] = React.useState<number | null>(null);
  const [save, setSave] = React.useState<SaveState>("saved");
  const [calc, setCalc] = React.useState(false);
  const [confirm, setConfirm] = React.useState(false);
  const [submitting, setSubmitting] = React.useState(false);
  const [clock, setClock] = React.useState(() => Date.now()); // server time, ms (drives every countdown)
  const viewedId = React.useRef<string | null>(null); // the question on screen (for "time is up" notices)
  const [advanceDlg, setAdvanceDlg] = React.useState<{ kind: "question" | "section"; id: string; last: boolean } | null>(null);
  const [advancing, setAdvancing] = React.useState(false);
  const [notice, setNotice] = React.useState<string | null>(null);

  const reloading = React.useRef(false);
  const lastReload = React.useRef(0);
  const reloadRef = React.useRef<() => void>(() => {});
  const sig = React.useRef(""); // where the server last said we were: "<section>|<question>"
  const dirty = React.useRef(new Map<string, Pending>());
  const seqs = React.useRef(new Map<string, number>());
  const offset = React.useRef(0); // server clock minus client clock, refreshed on every response
  const inflight = React.useRef(false);
  const timer = React.useRef<number | null>(null);
  const ended = React.useRef(false);

  const goResult = React.useCallback(() => {
    localStorage.removeItem(storeKey(attemptId));
    nav(`/student/assessments/attempt/${attemptId}/result`, { replace: true });
  }, [attemptId, nav]);

  // ---- load / resume (also restores answers that were typed but not yet confirmed saved)
  React.useEffect(() => {
    let alive = true;
    api.get<AttemptState>(`/learn/attempts/${attemptId}`).then(({ data }) => {
      if (!alive) return;
      if (data.status !== "in_progress") return goResult();
      offset.current = Date.parse(data.serverNow) - Date.now();
      const pending = readPending(attemptId);
      const merged: Record<string, SavedAnswer> = { ...data.answers };
      for (const [qid, p] of Object.entries(pending)) {
        merged[qid] = { answer: p.answer, marked: p.marked };
        dirty.current.set(qid, p);
        seqs.current.set(qid, p.seq);
      }
      setAnswers(merged);
      sig.current = `${data.timing?.activeSectionId ?? ""}|${data.timing?.activeQuestionId ?? ""}`;
      setAttempt(data);
      if (dirty.current.size) setSave("offline");
    }).catch((e) => alive && setError(e));
    return () => { alive = false; };
  }, [attemptId, goResult]);

  const questions = React.useMemo(
    () => (attempt?.sections ?? []).flatMap((s) => s.questions.map((q) => ({ q, section: s.title, sectionId: s.id, sectionInstructions: s.instructions }))),
    [attempt],
  );

  const persist = () => {
    try { localStorage.setItem(storeKey(attemptId), JSON.stringify(Object.fromEntries(dirty.current))); } catch { /* storage full or blocked: saving to the server still works */ }
  };

  const flush = React.useCallback(async (): Promise<boolean> => {
    if (inflight.current) return false;
    if (dirty.current.size === 0) { setSave("saved"); return true; }
    inflight.current = true;
    setSave("saving");
    const batch = [...dirty.current.entries()];
    try {
      const { data } = await api.put<{ serverNow: string; rejected?: string[] }>(`/learn/attempts/${attemptId}/answers`, {
        items: batch.map(([questionId, p]) => ({ questionId, answer: p.answer, marked: p.marked, seq: p.seq })),
      });
      offset.current = Date.parse(data.serverNow) - Date.now();
      for (const [qid, p] of batch) if (dirty.current.get(qid)?.seq === p.seq) dirty.current.delete(qid);
      persist();
      setSave(dirty.current.size ? "saving" : "saved");
      // Time was already up for these questions: the server kept nothing, so ask where we are now.
      if (data.rejected?.length) { lastReload.current = 0; reloadRef.current(); }
      return true;
    } catch (e) {
      if (e instanceof ApiError && e.status === 409) { ended.current = true; goResult(); return false; }
      if (e instanceof ApiError && e.status === 400) {
        for (const [qid] of batch) dirty.current.delete(qid); // a rejected answer would block the queue forever
        persist();
        setSave("saved");
        return false;
      }
      setSave("offline");
      return false;
    } finally {
      inflight.current = false;
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [attemptId, goResult]);

  const schedule = (ms = 700) => {
    if (timer.current) window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => void flush().then((ok) => { if (!ok && dirty.current.size && !ended.current) schedule(5000); }), ms);
  };

  const change = (q: LearnQuestion, answer: AnswerValue, marked?: boolean) => {
    if (!attempt) return;
    const prev = answers[q.id];
    const isMarked = marked ?? prev?.marked ?? false;
    // monotonic sequence: elapsed ms on the server clock (survives a refresh, stays far below the API limit)
    const base = Date.now() + offset.current - Date.parse(attempt.startedAt);
    const seq = Math.max((seqs.current.get(q.id) ?? 0) + 1, Math.floor(base));
    seqs.current.set(q.id, seq);
    dirty.current.set(q.id, { answer, marked: isMarked, seq });
    persist();
    setAnswers((a) => ({ ...a, [q.id]: { answer, marked: isMarked } }));
    setSave("saving");
    schedule();
  };

  React.useEffect(() => {
    const online = () => void flush();
    const beforeUnload = (e: BeforeUnloadEvent) => { if (dirty.current.size) { e.preventDefault(); e.returnValue = ""; } };
    window.addEventListener("online", online);
    window.addEventListener("beforeunload", beforeUnload);
    return () => { window.removeEventListener("online", online); window.removeEventListener("beforeunload", beforeUnload); };
  }, [flush]);

  const finish = React.useCallback(async () => {
    if (submitting) return;
    setSubmitting(true);
    for (let i = 0; i < 3 && dirty.current.size && !ended.current; i++) await flush();
    try {
      await api.post(`/learn/attempts/${attemptId}/submit`);
    } catch (e) {
      if (!(e instanceof ApiError && e.status === 409)) { setSubmitting(false); setConfirm(false); setError(e); return; }
    }
    goResult();
  }, [attemptId, flush, goResult, submitting]);

  // ---- timed assessments: the server decides when a question or section ends; we only ask where we are now
  const reload = React.useCallback(async (silent = false) => {
    if (reloading.current || Date.now() - lastReload.current < 1500) return;
    reloading.current = true;
    lastReload.current = Date.now();
    try {
      const { data } = await api.get<AttemptState>(`/learn/attempts/${attemptId}`);
      if (data.status !== "in_progress") { ended.current = true; goResult(); return; }
      offset.current = Date.parse(data.serverNow) - Date.now();
      const next = `${data.timing?.activeSectionId ?? ""}|${data.timing?.activeQuestionId ?? ""}`;
      if (!silent && next !== sig.current && !data.timing?.finished) {
        const [sid, qid] = next.split("|");
        setNotice(sid !== sig.current.split("|")[0]
          ? `Time is up for that section. "${data.sections.find((s) => s.id === sid)?.title ?? "The next section"}" has started.`
          : qid ? "Time is up for that question. The next question is open." : null);
        window.setTimeout(() => setNotice(null), 10_000);
      } else if (!silent && !data.timing?.finished && viewedId.current
        && data.sections.some((s) => s.questions.some((x) => x.id === viewedId.current && x.locked))) {
        // the question on screen ran out of time while the student was looking at it (they can still be in the section)
        setNotice("Time is up for the question you were on. It is now locked.");
        window.setTimeout(() => setNotice(null), 10_000);
      }
      sig.current = next;
      // keep what was typed but not yet confirmed saved on top of what the server has
      const pending = Object.fromEntries([...dirty.current].map(([k, p]) => [k, { answer: p.answer, marked: p.marked }]));
      setAnswers({ ...data.answers, ...pending });
      setAttempt(data);
      if (data.timing?.timed && data.timing.finished && !ended.current) { ended.current = true; void finish(); }
    } catch { /* offline or a hiccup: the next tick asks again */ } finally {
      reloading.current = false;
    }
  }, [attemptId, goResult, finish]);
  reloadRef.current = () => void reload();

  const advance = async (kind: "question" | "section", id: string, jumpTo?: number) => {
    if (advancing) return;
    setAdvancing(true);
    for (let i = 0; i < 5 && dirty.current.size && !ended.current; i++) {
      if (!(await flush())) await new Promise((r) => window.setTimeout(r, 200));
    }
    try {
      const { data } = await api.post<{ status: string; serverNow: string }>(`/learn/attempts/${attemptId}/advance`, { kind, id });
      offset.current = Date.parse(data.serverNow) - Date.now();
      if (data.status !== "in_progress") { ended.current = true; goResult(); return; }
      setAdvanceDlg(null);
      lastReload.current = 0;
      await reload(true);
      if (jumpTo !== undefined) setIndex(jumpTo); // the question that just opened
    } catch (e) {
      if (e instanceof ApiError && e.status === 409) { ended.current = true; goResult(); return; }
      setAdvanceDlg(null);
      setError(e);
    } finally {
      setAdvancing(false);
    }
  };

  // ---- browser-only proctoring: the browser reports, the server counts and may end the attempt
  const proctor = useProctor({
    attemptId,
    config: (attempt?.proctoring ?? {}) as ProctorConfig,
    active: !!attempt && !submitting,
    beforeSend: flush,
    onEnded: () => { ended.current = true; goResult(); },
  });

  // ---- server-authoritative countdown
  React.useEffect(() => {
    if (!attempt) return;
    const deadline = Date.parse(attempt.deadlineAt);
    // every clock that is running (the active ones and those of earlier sections / questions still open)
    const t = attempt.timing;
    const clocks = [
      ...Object.values(t?.sectionDeadlines ?? {}),
      ...Object.values(t?.questionDeadlines ?? {}),
      ...(t?.sectionDeadlineAt ? [t.sectionDeadlineAt] : []),
      ...(t?.questionDeadlineAt ? [t.questionDeadlineAt] : []),
    ].map((x) => Date.parse(x));
    const tick = () => {
      const nowMs = Date.now() + offset.current;
      const left = deadline - nowMs;
      setRemaining(left);
      setClock(nowMs);
      if (left <= 0 && !ended.current) { ended.current = true; void finish(); return; }
      // a section/question clock ran out: the server has already moved on, fetch the new position
      if (clocks.some((c) => c - nowMs <= 0) && !ended.current) void reload();
    };
    tick();
    const id = window.setInterval(tick, 1000);
    return () => window.clearInterval(id);
  }, [attempt, finish, reload]);

  if (error) return <div className="mx-auto max-w-xl p-8"><ErrorState error={error} onRetry={() => window.location.reload()} /></div>;
  if (!attempt) return <div className="mx-auto max-w-3xl space-y-4 p-8"><Skeleton className="h-10 w-full" /><Skeleton className="h-64 w-full" /></div>;
  if (questions.length === 0) return <div className="p-8 text-sm">This attempt has no questions.</div>;

  // ---- timed assessments: only the open question(s) of the active section can be shown or visited
  const timing = attempt.timing;
  const timed = !!timing?.timed;
  // The server decides what is open: the active section, earlier sections that may be revisited, and inside
  // them every question that is neither hidden (not reached) nor locked (its time is up).
  const openSections = new Set(timing?.openSectionIds ?? (timing?.activeSectionId ? [timing.activeSectionId] : []));
  const isOpen = (x: (typeof questions)[number]) =>
    !timed || (openSections.has(x.sectionId) && !x.q.hidden && !x.q.locked);
  const openIdx = questions.flatMap((x, i) => (isOpen(x) ? [i] : []));
  const clamped = Math.min(index, questions.length - 1);
  // When the question on screen closes, land on the newest open question of the section the student reached.
  const landing = (() => {
    const byId = questions.findIndex((x) => x.q.id === timing?.activeQuestionId);
    if (byId >= 0) return byId;
    const inActive = questions.findIndex((x) => x.sectionId === timing?.activeSectionId && isOpen(x));
    return inActive >= 0 ? inActive : (openIdx[0] ?? clamped);
  })();
  const at = timed && !isOpen(questions[clamped]) ? landing : clamped;
  const prevOpen = [...openIdx].reverse().find((i) => i < at);
  const nextOpen = openIdx.find((i) => i > at);
  const lastSection = timed && attempt.sections[attempt.sections.length - 1]?.id === timing?.activeSectionId;

  const cur = questions[at];
  if (timed && !isOpen(cur)) {
    // between two parts (the server moved on and we are fetching the new position)
    return <div className="flex min-h-screen items-center justify-center gap-2 text-sm text-muted-foreground"><Loader2 className="size-4 animate-spin" aria-hidden /> Loading the next part…</div>;
  }
  const q = cur.q;
  viewedId.current = q.id;
  // How the section on screen behaves
  const curSection = attempt.sections.find((s) => s.id === cur.sectionId);
  const questionTimed = !!curSection?.questions.some((x) => x.timeLimitSec);
  const backQuestions = !!curSection?.backQuestions;
  const oneWay = timed && questionTimed && !backQuestions; // move only with "Next question"
  const frontierId = timing?.frontierQuestions?.[cur.sectionId];
  const lastQuestionId = curSection?.questions[curSection.questions.length - 1]?.id;
  const onFrontier = questionTimed && q.id === frontierId;
  const canOpenNext = timed && onFrontier && q.id !== lastQuestionId; // "Next" opens a question not seen yet
  const inActiveSection = cur.sectionId === timing?.activeSectionId;
  const canFinishSection = timed && inActiveSection && (!questionTimed || frontierId === lastQuestionId);
  const sectionEnd = timing?.sectionDeadlines?.[cur.sectionId] ?? (inActiveSection ? timing?.sectionDeadlineAt : null);
  const questionEnd = timing?.questionDeadlines?.[q.id] ?? (q.id === timing?.activeQuestionId ? timing?.questionDeadlineAt : null);
  const sectionLeft = sectionEnd ? Date.parse(sectionEnd) - clock : null;
  const questionLeft = questionEnd ? Date.parse(questionEnd) - clock : null;
  const value = answers[q.id]?.answer ?? {};
  const marked = answers[q.id]?.marked ?? false;
  const answeredCount = questions.filter((x) => isAnswered(answers[x.q.id]?.answer)).length;
  const markedCount = questions.filter((x) => answers[x.q.id]?.marked).length;
  const low = remaining !== null && remaining <= 5 * 60_000;
  const veryLow = remaining !== null && remaining <= 60_000;
  const calcMode = attempt.calculator === "off" ? null : attempt.calculator;
  const firstOfSection = at === 0 || questions[at - 1].section !== cur.section;
  // The palette: one block per section in a timed assessment (with its state), a single grid otherwise.
  const SECTION_LABEL: Record<string, string> = { active: "Current", open: "Open", locked: "Locked", upcoming: "Not started" };
  const palette = timed
    ? attempt.sections.map((s) => ({
        id: s.id, title: s.title, label: SECTION_LABEL[s.state ?? "upcoming"] ?? "",
        items: questions.flatMap((x, i) => (x.sectionId === s.id ? [{ x, i }] : [])),
      }))
    : [{ id: "all", title: "", label: "", items: questions.map((x, i) => ({ x, i })) }];

  return (
    <div className="flex min-h-screen flex-col bg-background">
      <header className="sticky top-0 z-20 flex flex-wrap items-center gap-3 border-b border-border bg-card px-4 py-2.5">
        <div className="min-w-0 flex-1">
          <h1 className="truncate text-base font-semibold">{attempt.title}</h1>
          <p className="text-xs text-muted-foreground">Attempt {attempt.attemptNo} · {answeredCount} of {questions.length} answered</p>
        </div>
        <span
          role="timer" aria-live="off" aria-label="Time remaining"
          className={cn("rounded-md border px-3 py-1.5 font-mono text-lg font-semibold tabular-nums", veryLow ? "border-danger bg-danger-subtle text-danger-text" : low ? "border-warning bg-warning-subtle text-warning-text" : "border-border bg-background")}
        >
          {remaining === null ? "--:--" : fmtClock(remaining)}
        </span>
        {/* Announce only at a few thresholds: a timer that is read out every second is unusable with a screen reader. */}
        <span className="sr-only" role="status" aria-live="polite">{remaining === null ? "" : remaining <= 30_000 ? "30 seconds left" : remaining <= 60_000 ? "1 minute left" : remaining <= 5 * 60_000 ? "5 minutes left" : ""}</span>
        <span className="flex items-center gap-1 text-xs text-muted-foreground" aria-live="polite">
          {save === "saving" && <><Loader2 className="size-3.5 animate-spin" aria-hidden /> Saving…</>}
          {save === "saved" && <><CheckCircle2 className="size-3.5 text-success-text" aria-hidden /> Saved</>}
          {save === "offline" && <><WifiOff className="size-3.5 text-warning-text" aria-hidden /> Offline: your answers are kept and will sync</>}
        </span>
        {proctor.enabled && (
          <Badge variant={proctor.violations > 0 ? "warning" : "neutral"} title="Violations are counted by the server">
            <ShieldAlert className="size-3" aria-hidden /> Warnings {proctor.violations}/{proctor.max}
          </Badge>
        )}
        {calcMode && (
          <Button type="button" size="sm" variant={calc ? "default" : "outline"} onClick={() => setCalc((c) => !c)} aria-pressed={calc}>
            <CalcIcon className="size-4" aria-hidden /> Calculator
          </Button>
        )}
        <Button type="button" size="sm" onClick={() => setConfirm(true)}><Send className="size-4" aria-hidden /> Submit</Button>
      </header>

      <div className="mx-auto grid w-full max-w-6xl flex-1 gap-4 p-4 lg:grid-cols-[minmax(0,1fr)_16rem]">
        <main className="min-w-0 space-y-4" aria-label="Question">
          {notice && (
            <div role="status" className="flex items-start justify-between gap-3 rounded-lg border border-warning bg-warning-subtle px-4 py-2 text-sm text-warning-text">
              <span>{notice}</span>
              <button type="button" className="shrink-0 text-xs underline underline-offset-2" onClick={() => setNotice(null)}>Dismiss</button>
            </div>
          )}
          {(firstOfSection || timed) && (
            <div className="flex flex-wrap items-center gap-3 rounded-lg border border-border bg-secondary/40 px-4 py-2">
              <div className="min-w-0 flex-1">
                <p className="text-sm font-semibold">{cur.section}</p>
                {cur.sectionInstructions && <p className="text-xs text-muted-foreground">{cur.sectionInstructions}</p>}
                {timed && (
                  <p className="text-xs text-muted-foreground">
                    {oneWay
                      ? "Each question here is timed. You cannot go back to a question once you move on or its time ends."
                      : questionTimed
                        ? "Each question here is timed. You can go back to an earlier question until its own time ends. The timers keep running while you are on another question."
                        : sectionLeft !== null
                          ? "You can move between the questions of this section. When its time ends, the section is locked for good."
                          : timing?.backSections
                            ? "You can come back to this section later while it still has time."
                            : "When you finish this section you cannot return to it."}
                  </p>
                )}
                {timed && !inActiveSection && (
                  <p className="mt-1 text-xs text-warning-text">
                    You are revisiting an earlier section.{" "}
                    <button type="button" className="underline underline-offset-2" onClick={() => setIndex(landing)}>Go back to the section you are in</button>
                  </p>
                )}
              </div>
              {timed && sectionLeft !== null && <TimerChip label="Section" ms={sectionLeft} urgentMs={60_000} />}
              {timed && questionLeft !== null && <TimerChip label="Question" ms={questionLeft} urgentMs={10_000} />}
            </div>
          )}
          <article className="space-y-4 rounded-lg border border-border bg-card p-5 shadow-sm">
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant="primary">Question {at + 1} of {questions.length}</Badge>
              <Badge variant="outline">{q.marks} {q.marks === 1 ? "mark" : "marks"}</Badge>
              {marked && <Badge variant="warning"><Flag className="size-3" aria-hidden /> Marked for review</Badge>}
            </div>
            {q.passage && (
              <div className="rounded-md border border-border bg-muted/50 p-3"><MarkdownView source={q.passage} /></div>
            )}
            <MarkdownView source={q.qtype === "fill_blank" ? withBlankMarkers(q.stem) : q.stem} className="text-base" />
            <QuestionBody key={q.id} q={q} value={value} onChange={(v) => change(q, v)} />
          </article>
          <div className="flex flex-wrap items-center gap-2">
            {!oneWay && (
              <Button type="button" variant="outline" disabled={timed ? prevOpen === undefined : at === 0} onClick={() => setIndex(timed ? (prevOpen ?? at) : at - 1)}><ChevronLeft className="size-4" aria-hidden /> Previous</Button>
            )}
            <Button type="button" variant="outline" onClick={() => change(q, value, !marked)} aria-pressed={marked}>
              <Flag className="size-4" aria-hidden /> {marked ? "Unmark review" : "Mark for review"}
            </Button>
            {!oneWay && !canOpenNext && (
              <Button type="button" className="ml-auto" disabled={timed ? nextOpen === undefined : at === questions.length - 1} onClick={() => setIndex(timed ? (nextOpen ?? at) : at + 1)}>Next <ChevronRight className="size-4" aria-hidden /></Button>
            )}
            {canOpenNext && (
              <Button
                type="button" className="ml-auto" loading={advancing}
                // one-way: a deliberate step that locks this question, so ask first; with going back allowed it is harmless
                onClick={() => (oneWay ? setAdvanceDlg({ kind: "question", id: q.id, last: false }) : void advance("question", q.id, at + 1))}
              >
                Next question <ChevronRight className="size-4" aria-hidden />
              </Button>
            )}
            {canFinishSection && (
              <Button type="button" variant={oneWay ? "default" : "outline"} className={oneWay ? "ml-auto" : undefined} onClick={() => setAdvanceDlg({ kind: "section", id: cur.sectionId, last: lastSection })}>
                {lastSection ? "Finish and submit" : "Finish section"}
              </Button>
            )}
          </div>
        </main>

        <aside className="space-y-3 lg:sticky lg:top-20 lg:self-start" aria-label="Question palette">
          <div className="rounded-lg border border-border bg-card p-3 shadow-sm">
            <p className="mb-2 text-sm font-semibold">Questions</p>
            {palette.map((g) => (
            <div key={g.id} className="mb-3 last:mb-0">
              {g.title && (
                <p className="mb-1.5 flex items-center justify-between gap-2 text-xs font-medium">
                  <span className="min-w-0 truncate">{g.title}</span>
                  <span className="shrink-0 font-normal text-muted-foreground">{g.label}</span>
                </p>
              )}
            <div className="grid grid-cols-6 gap-1.5 lg:grid-cols-5">
              {g.items.map(({ x, i }) => {
                const a = isAnswered(answers[x.q.id]?.answer);
                const m = answers[x.q.id]?.marked;
                return (
                  <button
                    key={x.q.id} type="button" onClick={() => setIndex(i)}
                    disabled={!isOpen(x)}
                    title={isOpen(x) ? undefined : x.q.locked ? "Time is up for this question" : "Not open yet"}
                    aria-label={`Question ${i + 1}${a ? ", answered" : ", not answered"}${m ? ", marked for review" : ""}${isOpen(x) ? "" : x.q.locked ? ", closed" : ", not open yet"}`}
                    aria-current={i === at ? "true" : undefined}
                    className={cn(
                      "relative h-8 rounded-md border text-xs font-medium tabular-nums focus-visible:outline-2 focus-visible:outline-ring",
                      a ? "border-success bg-success-subtle text-success-text" : "border-border bg-background text-foreground",
                      i === at && "ring-2 ring-primary",
                      !isOpen(x) && "cursor-not-allowed opacity-50",
                    )}
                  >
                    {x.q.locked ? <Lock className="mx-auto size-3" aria-hidden /> : i + 1}
                    {m && <span aria-hidden className="absolute -right-1 -top-1 size-2.5 rounded-full bg-warning" />}
                  </button>
                );
              })}
            </div>
            </div>
            ))}
            <ul className="mt-3 space-y-1 text-xs text-muted-foreground">
              <li><span className="mr-1.5 inline-block size-2.5 rounded-sm border border-success bg-success-subtle align-middle" />Answered ({answeredCount})</li>
              <li><span className="mr-1.5 inline-block size-2.5 rounded-sm border border-border align-middle" />Not answered ({questions.length - answeredCount})</li>
              <li><span className="mr-1.5 inline-block size-2.5 rounded-full bg-warning align-middle" />Marked for review ({markedCount})</li>
            </ul>
          </div>
        </aside>
      </div>

      <Dialog open={!!proctor.warning && !proctor.needFullscreen && !proctor.conflict} onOpenChange={(o) => !o && proctor.dismissWarning()}>
        <DialogContent>
          <DialogTitle>Warning {proctor.warning?.n} of {proctor.max}</DialogTitle>
          <DialogDescription>{proctor.warning?.message}</DialogDescription>
          <p className="text-sm">
            {proctor.warning && proctor.max - proctor.warning.n > 0
              ? <>Your attempt will be submitted automatically after <strong>{proctor.max - proctor.warning.n}</strong> more {proctor.max - proctor.warning.n === 1 ? "warning" : "warnings"}.</>
              : "Your attempt is being ended."}
            {" "}The timer keeps running.
          </p>
          <div className="flex justify-end pt-2"><Button onClick={proctor.dismissWarning}>I understand, continue</Button></div>
        </DialogContent>
      </Dialog>

      {proctor.needFullscreen && !proctor.conflict && (
        <div role="alertdialog" aria-modal="true" aria-labelledby="fs-title" className="fixed inset-0 z-50 flex items-center justify-center bg-background/95 p-6">
          <div className="max-w-md space-y-3 rounded-lg border border-border bg-card p-6 text-center shadow-lg">
            <Maximize className="mx-auto size-8 text-primary" aria-hidden />
            <h2 id="fs-title" className="text-lg font-semibold">Full screen is required</h2>
            <p className="text-sm text-muted-foreground">
              This test must be taken in full-screen mode. Leaving full screen is recorded and counts as a warning ({proctor.violations} of {proctor.max} used).
              The timer keeps running.
            </p>
            <Button onClick={() => void proctor.enterFullscreen()}>Enter full screen</Button>
          </div>
        </div>
      )}

      {proctor.conflict && (
        <div role="alertdialog" aria-modal="true" aria-labelledby="sess-title" className="fixed inset-0 z-50 flex items-center justify-center bg-background/95 p-6">
          <div className="max-w-md space-y-3 rounded-lg border border-border bg-card p-6 text-center shadow-lg">
            <ShieldAlert className="mx-auto size-8 text-warning-text" aria-hidden />
            <h2 id="sess-title" className="text-lg font-semibold">This attempt is open in another tab</h2>
            <p className="text-sm text-muted-foreground">Only one tab can take the test. This is recorded in the report. Close the other tab, or continue here.</p>
            <Button onClick={proctor.takeBack}>Continue in this tab</Button>
          </div>
        </div>
      )}

      {calc && calcMode && <Calculator mode={calcMode} className="fixed bottom-4 right-4 z-30 shadow-lg" />}

      <Dialog open={!!advanceDlg} onOpenChange={(o) => !advancing && !o && setAdvanceDlg(null)}>
        <DialogContent>
          <DialogTitle>{advanceDlg?.kind === "question" ? "Go to the next question?" : advanceDlg?.last ? "Finish and submit?" : "Finish this section?"}</DialogTitle>
          <DialogDescription>
            {advanceDlg?.kind === "question"
              ? "You cannot come back to this question once you move on."
              : advanceDlg?.last
                ? "This was the last section. Your attempt will be submitted and you cannot change your answers."
                : timing?.backSections
                  ? "The next section starts right away. You can come back to this one while its time lasts."
                  : "You cannot return to this section once you finish it. The next section starts right away."}
          </DialogDescription>
          <div className="flex justify-end gap-2 pt-2">
            <Button variant="outline" disabled={advancing} onClick={() => setAdvanceDlg(null)}>Stay here</Button>
            <Button disabled={advancing} onClick={() => advanceDlg && void advance(advanceDlg.kind, advanceDlg.id)}>
              {advancing && <Loader2 className="size-4 animate-spin" aria-hidden />} {advanceDlg?.kind === "question" ? "Next question" : advanceDlg?.last ? "Finish and submit" : "Finish section"}
            </Button>
          </div>
        </DialogContent>
      </Dialog>

      <Dialog open={confirm} onOpenChange={(o) => !submitting && setConfirm(o)}>
        <DialogContent>
          <DialogTitle>Submit this attempt?</DialogTitle>
          <DialogDescription>You cannot change your answers after you submit.</DialogDescription>
          <ul className="space-y-1 text-sm">
            <li>Answered: <strong>{answeredCount}</strong> of {questions.length}</li>
            {questions.length - answeredCount > 0 && <li className="text-warning-text">Not answered: <strong>{questions.length - answeredCount}</strong></li>}
            {markedCount > 0 && <li>Marked for review: <strong>{markedCount}</strong></li>}
            {timed && !lastSection && <li className="text-warning-text">This test has timed sections. Submitting now ends the whole attempt, including the sections you have not reached.</li>}
          </ul>
          <div className="flex justify-end gap-2 pt-2">
            <Button variant="outline" disabled={submitting} onClick={() => setConfirm(false)}>Keep working</Button>
            <Button disabled={submitting} onClick={() => void finish()}>{submitting && <Loader2 className="size-4 animate-spin" aria-hidden />} Submit now</Button>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
}
