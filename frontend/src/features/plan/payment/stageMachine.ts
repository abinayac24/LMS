import type { GatewayOutcome, PaidDetails } from "./types";

/**
 * idle -> summary -> preparing -> checkout -> verifying -> success | failed | cancelled
 *
 * Pure and framework-free so it can be unit-tested and reused by the real gateway.
 */
export type StagePhase =
  | "summary"
  | "preparing"
  | "checkout"
  | "verifying"
  | "success"
  | "failed"
  | "cancelled";

export interface StageState {
  phase: StagePhase;
  /** Hint shown under the card while the payer is in the hosted window. */
  hint: string | null;
  details: PaidDetails | null;
  failure: string | null;
}

export type StageEvent =
  | { type: "pay" }
  | { type: "prepared" }
  | { type: "hint"; text: string }
  | { type: "outcome"; outcome: GatewayOutcome }
  | { type: "verified"; outcome: GatewayOutcome }
  | { type: "error"; message: string }
  | { type: "retry" };

export const initialStageState: StageState = { phase: "summary", hint: null, details: null, failure: null };

/** True while the full-screen layer (card travelled to the centre) is showing. */
export const isOverlayPhase = (p: StagePhase): boolean => p !== "summary";

/** True while we are working and the payer must not close the window. */
export const isBusyPhase = (p: StagePhase): boolean => p === "preparing" || p === "checkout" || p === "verifying";

export function stageReducer(state: StageState, event: StageEvent): StageState {
  switch (event.type) {
    case "pay":
      return state.phase === "summary" ? { ...initialStageState, phase: "preparing" } : state;
    case "prepared":
      return state.phase === "preparing" ? { ...state, phase: "checkout" } : state;
    case "hint":
      return state.phase === "checkout" ? { ...state, hint: event.text } : state;
    case "outcome":
      if (state.phase !== "checkout") return state;
      if (event.outcome.kind === "paid") return { ...state, phase: "verifying", hint: null };
      if (event.outcome.kind === "cancelled") return { ...state, phase: "cancelled", hint: null };
      return { ...state, phase: "failed", hint: null, failure: event.outcome.reason };
    case "verified":
      if (state.phase !== "verifying") return state;
      if (event.outcome.kind === "paid") return { ...state, phase: "success", details: event.outcome.details };
      if (event.outcome.kind === "cancelled") return { ...state, phase: "cancelled" };
      return { ...state, phase: "failed", failure: event.outcome.reason };
    case "error":
      return isBusyPhase(state.phase) ? { ...state, phase: "failed", hint: null, failure: event.message } : state;
    case "retry":
      return state.phase === "failed" || state.phase === "cancelled" ? { ...initialStageState } : state;
    default:
      return state;
  }
}
