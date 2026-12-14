/**
 * Payment stage: shared types.
 *
 * The stage (animation + state machine) knows nothing about Razorpay. It talks to a
 * `PaymentGateway`. Phase 8b-1 ships a mock gateway; the real one (8b-3) implements the same
 * interface, so the animation does not change when real money is connected.
 *
 * Card data is NEVER handled here: card/UPI/net-banking entry happens inside the gateway's own
 * hosted window. The stage only ever sees the outcome and safe display details.
 */

export interface OrderLine {
  label: string;
  /** Already formatted for display, e.g. "₹50,000.00". */
  amount: string;
}

/** What is being paid for. Display-only: the server owns the real amounts. */
export interface StageOrder {
  institution: string;
  /** e.g. "Pro plan, 12 months". */
  title: string;
  /** Invoice number if one exists (Way 1). A self-serve proforma has none yet. */
  invoiceNumber: string | null;
  lines: OrderLine[];
  /** Formatted grand total, e.g. "₹59,000.00". */
  total: string;
  currency: string;
}

/** Safe, display-only facts about how the payment was made (never card number, CVV or expiry). */
export interface PaidDetails {
  /** "Card", "UPI", "Net banking", "Wallet". */
  methodLabel: string;
  /** "Visa •••• 4242", "name@okbank", "HDFC Bank", "Paytm". */
  methodDetail: string;
  /** Gateway payment id, shown on the receipt. */
  reference: string;
  /** Invoice number issued by the server, when it is created at settle time. */
  invoiceNumber: string | null;
  /** ISO timestamp from the server. */
  paidAt: string;
}

export type GatewayOutcome =
  | { kind: "paid"; details: PaidDetails }
  | { kind: "failed"; reason: string }
  | { kind: "cancelled" };

export interface PaymentGateway {
  /** Create the order on the server. Resolves when the payment window can open. */
  prepare(): Promise<void>;
  /**
   * Open the hosted payment window and wait for the payer. `hint` lets the gateway tell the payer
   * what to do next ("Approve the request in your UPI app").
   */
  open(hint: (text: string) => void): Promise<GatewayOutcome>;
  /** Server-side confirmation of a payer-reported success. Resolves with the verified outcome. */
  confirm(outcome: Extract<GatewayOutcome, { kind: "paid" }>): Promise<GatewayOutcome>;
}
