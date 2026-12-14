import { api, ApiError } from "@/lib/api";
import type { GatewayOutcome, PaidDetails, PaymentGateway } from "./types";

/**
 * The real gateway (Phase 8b-3): Razorpay Standard Checkout.
 *
 * Card, UPI, net-banking and wallet details are typed ONLY inside Razorpay's own window; this code
 * and our servers never see them. What the browser learns is an order id, a payment id and a
 * signature, which the server verifies and cross-checks with Razorpay before anything is applied.
 * The amount shown comes from the server's order, never from a value computed here.
 */

const SCRIPT_URL = "https://checkout.razorpay.com/v1/checkout.js";

interface Started {
  keyId: string;
  orderId: string;
  amountMinor: number;
  currency: string;
  description: string;
}
interface Receipt {
  invoiceNumber: string | null;
  amountMinor: number;
  currency: string;
  method: string | null;
  methodDetail: string | null;
  paidAt: string | null;
  paymentId: string | null;
}
interface OrderState {
  state: "pending" | "paid" | "failed" | "review";
  reason: string | null;
  receipt?: Receipt;
}
interface RazorpaySuccess {
  razorpay_payment_id: string;
  razorpay_order_id: string;
  razorpay_signature: string;
}
interface RazorpayFailure {
  error?: { description?: string };
}
interface RazorpayInstance {
  open(): void;
  close(): void;
  on(event: "payment.failed", cb: (r: RazorpayFailure) => void): void;
}
type RazorpayCtor = new (options: Record<string, unknown>) => RazorpayInstance;

/** Never let the payer stare at a spinner: after this long the start call is reported as slow. Starting
 *  again is safe, the server hands back the SAME order. */
const START_TIMEOUT_MS = 45_000;

function withTimeout<T>(promise: Promise<T>, ms: number): Promise<T> {
  return new Promise<T>((resolve, reject) => {
    const timer = setTimeout(
      () => reject(new Error("The payment service is taking too long to answer. Nothing was charged. Please try again.")),
      ms,
    );
    promise.then(
      (v) => { clearTimeout(timer); resolve(v); },
      (e: unknown) => { clearTimeout(timer); reject(e); },
    );
  });
}

const sleep = (ms: number) => new Promise<void>((r) => setTimeout(r, ms));

const METHOD_LABEL: Record<string, string> = {
  card: "Card",
  upi: "UPI",
  netbanking: "Net banking",
  wallet: "Wallet",
};

let scriptPromise: Promise<RazorpayCtor> | null = null;
function loadCheckout(): Promise<RazorpayCtor> {
  const existing = (window as unknown as { Razorpay?: RazorpayCtor }).Razorpay;
  if (existing) return Promise.resolve(existing);
  scriptPromise ??= new Promise<RazorpayCtor>((resolve, reject) => {
    const el = document.createElement("script");
    el.src = SCRIPT_URL;
    el.async = true;
    el.onload = () => {
      const ctor = (window as unknown as { Razorpay?: RazorpayCtor }).Razorpay;
      if (ctor) resolve(ctor);
      else reject(new Error("The payment window could not be loaded."));
    };
    el.onerror = () => {
      scriptPromise = null;
      reject(new Error("The payment window could not be loaded. Check your connection and try again."));
    };
    document.head.appendChild(el);
  });
  return scriptPromise;
}

/** After a few failed starts in a row the screen stops hammering and points to the bank details. */
const failures: number[] = [];
const DEGRADED_AFTER = 3;
const DEGRADED_WINDOW_MS = 2 * 60 * 1000;
function recordStartFailure() {
  failures.push(Date.now());
  while (failures.length && Date.now() - failures[0]! > DEGRADED_WINDOW_MS) failures.shift();
}
function degraded() {
  return failures.filter((t) => Date.now() - t < DEGRADED_WINDOW_MS).length >= DEGRADED_AFTER;
}

export interface RazorpayGatewayOptions {
  /** Way 1: pay an issued invoice. */
  invoiceId?: string;
  /** Way 2: self-serve "Buy now" of a plan (renew the current one, or change to `planId`). */
  purchase?: { kind: "renew" | "change"; planId?: string };
  payer: { name: string; email: string };
  institution: string;
}

export function createRazorpayGateway(opts: RazorpayGatewayOptions): PaymentGateway {
  let started: Started | null = null;
  let ctor: RazorpayCtor | null = null;
  let reported: RazorpaySuccess | null = null;
  // One key for this attempt: if the start call is repeated (slow network, double click, another tab) the
  // server answers with the SAME order instead of creating a second one.
  const idempotencyKey = crypto.randomUUID();

  const toDetails = (r: Receipt): PaidDetails => ({
    methodLabel: (r.method && METHOD_LABEL[r.method]) || "Online payment",
    methodDetail: r.methodDetail ?? "",
    reference: r.paymentId ?? "",
    invoiceNumber: r.invoiceNumber,
    paidAt: r.paidAt ?? new Date().toISOString(),
  });

  return {
    async prepare() {
      if (degraded()) {
        throw new Error(
          "Online payment is having trouble right now. Please try again in a few minutes, or pay with the bank details printed on your invoice.",
        );
      }
      try {
        const headers = { "Idempotency-Key": idempotencyKey };
        [ctor, started] = await withTimeout(
          Promise.all([
            loadCheckout(),
            (opts.purchase
              ? api.post<Started>("/plan/purchases", opts.purchase, headers)
              : api.post<Started>(`/plan/invoices/${opts.invoiceId}/pay`, {}, headers)
            ).then((r) => r.data),
          ]),
          START_TIMEOUT_MS,
        );
      } catch (e) {
        // A refusal (409, 422, 429) is a real answer, not trouble with the service.
        if (!(e instanceof ApiError) || e.status >= 500) recordStartFailure();
        throw e;
      }
      failures.length = 0;
    },

    open(hint) {
      return new Promise<GatewayOutcome>((resolve) => {
        if (!ctor || !started) {
          resolve({ kind: "failed", reason: "The payment could not be started." });
          return;
        }
        let done = false;
        const finish = (outcome: GatewayOutcome) => {
          if (done) return;
          done = true;
          resolve(outcome);
        };
        const rzp = new ctor({
          key: started.keyId,
          order_id: started.orderId,
          amount: started.amountMinor,
          currency: started.currency,
          name: opts.institution,
          description: started.description,
          prefill: { name: opts.payer.name, email: opts.payer.email },
          theme: { color: "#2563eb" },
          modal: { ondismiss: () => finish({ kind: "cancelled" }), confirm_close: true },
          handler: (r: RazorpaySuccess) => {
            reported = r;
            hint("Confirming your payment…");
            finish({
              kind: "paid",
              details: {
                methodLabel: "Online payment",
                methodDetail: "",
                reference: r.razorpay_payment_id,
                invoiceNumber: null,
                paidAt: new Date().toISOString(),
              },
            });
          },
        });
        rzp.on("payment.failed", (e) => {
          finish({
            kind: "failed",
            reason: e.error?.description || "The payment did not go through. You have not been charged.",
          });
          rzp.close();
        });
        rzp.open();
      });
    },

    async confirm(outcome) {
      if (!reported || !started) return { kind: "failed", reason: "The payment result is missing." };
      const orderId = started.orderId;
      // The money has already left the payer: a slow or failed confirm call must NEVER read as a failed
      // payment. The server settles by itself, so on any error we keep asking for the state instead.
      let state: OrderState = { state: "pending" } as OrderState;
      try {
        state = (
          await api.post<OrderState>("/plan/payments/verify", {
            orderId,
            paymentId: reported.razorpay_payment_id,
            signature: reported.razorpay_signature,
          })
        ).data;
      } catch {
        state = { state: "pending" } as OrderState;
      }
      // The settle may still be running (or the webhook on its way): look again for up to ~2 minutes.
      // Backs off after an error (and obeys the server's Retry-After) so a struggling server or a rate
      // limit is never hammered; the wait is capped and jittered so many payers do not retry in step.
      let wait = 3000;
      const deadline = Date.now() + 4 * 60 * 1000;
      for (let i = 0; i < 40 && state.state === "pending" && Date.now() < deadline; i++) {
        await sleep(wait + Math.random() * 500);
        try {
          state = (await api.get<OrderState>(`/plan/payments/${orderId}`)).data;
          wait = 3000;
        } catch (e) {
          // a short outage or a limit: keep waiting, the payment is not lost
          const asked = e instanceof ApiError && e.retryAfter ? e.retryAfter * 1000 : 0;
          wait = Math.min(Math.max(asked, wait * 2), 15000);
        }
      }
      if (state.state === "paid" && state.receipt) return { kind: "paid", details: toDetails(state.receipt) };
      if (state.state === "review") {
        return {
          kind: "failed",
          reason:
            "Your payment was received, but it needs a quick check by your provider. You will not be charged twice; they will contact you.",
        };
      }
      if (state.state === "pending") {
        // Still not confirmed: keep the payer informed instead of claiming success or failure.
        return {
          kind: "failed",
          reason:
            "Your payment is still being confirmed. Do not pay again. Refresh this page in a minute: your invoice will show as paid and your plan will update.",
        };
      }
      void outcome;
      return { kind: "failed", reason: state.reason || "The payment did not go through." };
    },
  };
}
