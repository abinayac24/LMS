import { useCallback, useEffect, useReducer, useRef, useState } from "react";
import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import {
  ArrowLeft,
  ArrowLeftRight,
  Check,
  ChevronDown,
  ChevronUp,
  CreditCard,
  Loader2,
  Lock,
  RotateCcw,
  Wallet,
  X,
} from "lucide-react";
import { errorMessage } from "@/lib/api";
import "./payment-stage.css";
import { PaymentCard } from "./PaymentCard";
import { Receipt } from "./Receipt";
import { queryClient } from "@/lib/queryClient";
import { announce, syncPlanState, useOtherTabPaying } from "./paymentSync";
import { initialStageState, isOverlayPhase, stageReducer } from "./stageMachine";
import type { PaymentGateway, StageOrder } from "./types";

const BLUE_SHADOW = "drop-shadow(0 20px 40px rgba(59, 130, 246, 0.3))";
const GREEN_SHADOW = "drop-shadow(0 10px 40px rgba(34, 197, 94, 0.5))";
const RED_SHADOW = "drop-shadow(0 10px 40px rgba(239, 68, 68, 0.45))";
const AMBER_SHADOW = "drop-shadow(0 10px 40px rgba(245, 158, 11, 0.45))";

export type StageResult = "paid" | "closed";

interface Props {
  order: StageOrder;
  gateway: PaymentGateway;
  /** Payer leaves from the summary screen (nothing was started). */
  onBack: () => void;
  /** Payer leaves from the result screen: "paid" after success, "closed" after failed/cancelled. */
  onFinished: (result: StageResult) => void;
}

/**
 * The animated checkout. Layout, card, travel, processing and success follow the approved
 * "payment v2" prototype; failed, cancelled and "confirming" are new states in the same style.
 */
export function PaymentStage({ order, gateway, onBack, onFinished }: Props) {
  const [state, dispatch] = useReducer(stageReducer, initialStageState);
  const reduced = useReducedMotion() ?? false;
  const alive = useRef(true);
  const [open, setOpen] = useState({ plan: false, billing: false });

  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
    };
  }, []);

  const pay = useCallback(async () => {
    dispatch({ type: "pay" });
    try {
      await gateway.prepare();
      if (!alive.current) return;
      dispatch({ type: "prepared" });
      const outcome = await gateway.open((text) => alive.current && dispatch({ type: "hint", text }));
      if (!alive.current) return;
      dispatch({ type: "outcome", outcome });
      if (outcome.kind === "paid") {
        const verified = await gateway.confirm(outcome);
        if (alive.current) dispatch({ type: "verified", outcome: verified });
      }
    } catch (e) {
      if (alive.current) dispatch({ type: "error", message: errorMessage(e) });
    }
  }, [gateway]);

  const { phase } = state;
  const overlay = isOverlayPhase(phase);
  const working = phase === "preparing" || phase === "checkout" || phase === "verifying";

  // Tell the other tabs of this browser what this one is doing, and hear about theirs.
  const otherTabPaying = useOtherTabPaying();
  useEffect(() => {
    announce(working ? "busy" : "idle");
  }, [working]);
  useEffect(() => {
    if (phase === "success" || phase === "failed" || phase === "cancelled") announce("changed");
    // The plan is active the moment the receipt shows: bring the banner and restrictions up to date now,
    // not at the next reload.
    if (phase === "success") syncPlanState(queryClient);
  }, [phase]);

  // Leaving while a payment is being started, made or confirmed: warn. (Nothing is lost either way: the
  // order can be resumed and a payment made is confirmed by the server on its own.)
  useEffect(() => {
    if (!working) return;
    const warn = (e: BeforeUnloadEvent) => {
      e.preventDefault();
      e.returnValue = "";
    };
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [working]);

  useEffect(() => {
    if (phase !== "summary") return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onBack();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [phase, onBack]);

  const cardAnimate =
    phase === "success"
      ? { y: -10, scale: 0.95, filter: GREEN_SHADOW }
      : phase === "failed"
        ? { y: -10, scale: 0.95, filter: RED_SHADOW }
        : phase === "cancelled"
          ? { y: -10, scale: 0.95, filter: AMBER_SHADOW }
          : { y: -30, scale: 1, filter: BLUE_SHADOW };

  const travel = reduced ? { duration: 0 } : { type: "spring" as const, stiffness: 80, damping: 20 };

  return (
    <>
      <motion.div
        className="ps-root"
        animate={{ opacity: overlay ? 0 : 1, scale: overlay ? 0.95 : 1, pointerEvents: overlay ? "none" : "auto" }}
        transition={{ duration: reduced ? 0 : 0.4 }}
      >
        {/* Left: what will be paid */}
        <div className="ps-left">
          <h2 className="ps-h2">Payment Method</h2>

          <div className="ps-tabs">
            <div className="ps-tab">
              <Wallet className="ps-tab-icon" />
              <span className="ps-tab-label">UPI &amp; wallets</span>
            </div>
            <div className="ps-tab">
              <CreditCard className="ps-tab-icon" />
              <span className="ps-tab-label">Cards</span>
            </div>
            <div className="ps-tab">
              <ArrowLeftRight className="ps-tab-icon" />
              <span className="ps-tab-label">Net banking</span>
            </div>
          </div>

          <p className="ps-subtitle">You choose how to pay in the secure payment window.</p>

          <div className="ps-form">
            {order.lines.map((l) => (
              <div key={l.label} className="ps-line">
                <span>{l.label}</span>
                <span>{l.amount}</span>
              </div>
            ))}
            <div className="ps-line ps-line-total">
              <span>Total</span>
              <span>{order.total}</span>
            </div>
            <div className="ps-note">
              <Lock size={14} /> Card and bank details are entered only in the secure window and never reach us.
            </div>
          </div>

          {otherTabPaying && (
            <div className="ps-note" role="status">
              A payment is in progress in another window. Finish it there first, or wait a minute before paying again here.
            </div>
          )}

          <div className="ps-actions">
            <button type="button" className="ps-btn-back" onClick={onBack}>
              <ArrowLeft size={16} /> Back
            </button>
            <button type="button" className="ps-btn-finish" onClick={pay} disabled={overlay}>
              Pay {order.total} <Check size={16} />
            </button>
          </div>
        </div>

        {/* Right: summary with the card */}
        <div className="ps-right">
          <h2 className="ps-h2">Summary</h2>

          <div className="ps-accordion">
            <div
              className="ps-accordion-header"
              role="button"
              tabIndex={0}
              aria-expanded={open.plan}
              onClick={() => setOpen((o) => ({ ...o, plan: !o.plan }))}
              onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && setOpen((o) => ({ ...o, plan: !o.plan }))}
            >
              {open.plan ? <ChevronUp className="ps-accordion-icon" /> : <ChevronDown className="ps-accordion-icon" />}
              <span>Plan</span>
            </div>
            {open.plan && <div className="ps-accordion-body ps-pm-title">{order.title}</div>}
          </div>

          <div className="ps-accordion">
            <div
              className="ps-accordion-header"
              role="button"
              tabIndex={0}
              aria-expanded={open.billing}
              onClick={() => setOpen((o) => ({ ...o, billing: !o.billing }))}
              onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && setOpen((o) => ({ ...o, billing: !o.billing }))}
            >
              {open.billing ? <ChevronUp className="ps-accordion-icon" /> : <ChevronDown className="ps-accordion-icon" />}
              <span>Billed to</span>
            </div>
            {open.billing && <div className="ps-accordion-body ps-pm-title">{order.institution}</div>}
          </div>

          <div className="ps-accordion">
            <div className="ps-accordion-header">
              <ChevronUp className="ps-accordion-icon" />
              <span>Payment</span>
            </div>
            <div className="ps-accordion-body">
              <div className="ps-pm-title">
                <CreditCard className="ps-pm-icon" />
                <span>Secure online payment</span>
              </div>
              <div className="ps-card-scene">
                {!overlay && (
                  <motion.div layoutId="payment-card" style={{ width: "100%", height: "100%" }}>
                    <PaymentCard order={order} animating={false} />
                  </motion.div>
                )}
              </div>
            </div>
          </div>
        </div>
      </motion.div>

      <AnimatePresence>
        {overlay && (
          <motion.div
            className="ps-overlay"
            role="dialog"
            aria-modal="true"
            aria-label="Payment"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ duration: reduced ? 0 : 0.5 }}
          >
            <motion.div
              layoutId="payment-card"
              className="ps-card-scene ps-centered-card"
              transition={travel}
              animate={cardAnimate}
              style={{ zIndex: 10 }}
            >
              <PaymentCard order={order} animating={working} invoiceNumber={state.details?.invoiceNumber} />
              {working && <div className="ps-radar" />}
              {phase === "success" && <div className="ps-wave ps-wave-green" />}
              {phase === "failed" && <div className="ps-wave ps-wave-red" />}
              {phase === "cancelled" && <div className="ps-wave ps-wave-amber" />}
            </motion.div>

            <AnimatePresence mode="wait">
              {working && (
                <motion.div
                  key={phase}
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -20 }}
                  className="ps-message"
                  style={{ position: "absolute", top: "65%" }}
                  role="status"
                  aria-live="polite"
                >
                  <Loader2 size={36} className="ps-spinner" />
                  <h2 className="ps-title" style={{ fontSize: 24, fontWeight: 500 }}>
                    {phase === "preparing" && "Preparing your secure payment..."}
                    {phase === "checkout" && "Complete the payment in the secure window"}
                    {phase === "verifying" && "Confirming your payment..."}
                  </h2>
                  <p className="ps-subtitle-lg">
                    {phase === "checkout" && state.hint
                      ? state.hint
                      : phase === "verifying"
                        ? "This can take a few seconds. Please do not close this window."
                        : "Please do not close this window."}
                  </p>
                </motion.div>
              )}

              {phase === "success" && state.details && (
                <motion.div key="success" className="ps-success-wrap">
                  <Receipt order={order} details={state.details} reduced={reduced} />

                  <motion.div
                    initial={{ opacity: 0, y: reduced ? 150 : 50 }}
                    animate={{ opacity: 1, y: 150 }}
                    transition={reduced ? { duration: 0 } : { delay: 0.4, duration: 0.5, type: "spring" }}
                    className="ps-message"
                    style={{ position: "absolute", left: -150, width: 300 }}
                    role="status"
                  >
                    <motion.svg
                      xmlns="http://www.w3.org/2000/svg"
                      width="80"
                      height="80"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="#22c55e"
                      strokeWidth="1.2"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      style={{ marginBottom: 12 }}
                      aria-hidden="true"
                    >
                      <motion.circle
                        cx="12"
                        cy="12"
                        r="10.5"
                        initial={{ pathLength: reduced ? 1 : 0 }}
                        animate={{ pathLength: 1 }}
                        transition={{ duration: reduced ? 0 : 0.7, ease: "easeInOut" }}
                      />
                      <motion.path
                        d="M7.5 12.5l3 3 6-6.5"
                        initial={{ pathLength: reduced ? 1 : 0 }}
                        animate={{ pathLength: 1 }}
                        transition={{ delay: reduced ? 0 : 0.5, duration: reduced ? 0 : 0.5, ease: "easeOut" }}
                      />
                    </motion.svg>
                    <h2 className="ps-title">Payment Successful!</h2>
                    <div className="ps-result-actions">
                      <button type="button" className="ps-btn-finish" onClick={() => onFinished("paid")} autoFocus>
                        Continue <Check size={16} />
                      </button>
                    </div>
                  </motion.div>
                </motion.div>
              )}

              {(phase === "failed" || phase === "cancelled") && (
                <motion.div
                  key={phase}
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -20 }}
                  className="ps-message"
                  style={{ position: "absolute", top: "65%", maxWidth: 420 }}
                  role="alert"
                >
                  <X size={36} color={phase === "failed" ? "#ef4444" : "#f59e0b"} style={{ marginBottom: 16 }} />
                  <h2 className="ps-title" style={{ fontSize: 24, fontWeight: 600 }}>
                    {phase === "failed" ? "Payment not completed" : "Payment cancelled"}
                  </h2>
                  <p className="ps-subtitle-lg">
                    {phase === "failed" ? state.failure : "You closed the payment window. You have not been charged."}
                  </p>
                  <div className="ps-result-actions">
                    <button type="button" className="ps-btn-back" onClick={() => onFinished("closed")}>
                      Close
                    </button>
                    <button type="button" className="ps-btn-finish" onClick={() => dispatch({ type: "retry" })} autoFocus>
                      <RotateCcw size={16} /> Try again
                    </button>
                  </div>
                </motion.div>
              )}
            </AnimatePresence>
          </motion.div>
        )}
      </AnimatePresence>
    </>
  );
}
