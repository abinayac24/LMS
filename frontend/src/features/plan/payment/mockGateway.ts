import type { GatewayOutcome, PaidDetails, PaymentGateway } from "./types";

/**
 * A fake gateway for the animation (Phase 8b-1) and for tests. It moves no money and calls no
 * server. The real Razorpay gateway (Phase 8b-3) implements the same `PaymentGateway` interface.
 */
export type MockScenario = "card" | "upi" | "netbanking" | "wallet" | "failed" | "cancelled" | "slow-confirm";

const sleep = (ms: number) => new Promise<void>((r) => setTimeout(r, ms));

const DETAILS: Record<"card" | "upi" | "netbanking" | "wallet", Pick<PaidDetails, "methodLabel" | "methodDetail">> = {
  card: { methodLabel: "Card", methodDetail: "Visa •••• 4242" },
  upi: { methodLabel: "UPI", methodDetail: "student@okbank" },
  netbanking: { methodLabel: "Net banking", methodDetail: "HDFC Bank" },
  wallet: { methodLabel: "Wallet", methodDetail: "Paytm" },
};

export function createMockGateway(scenario: MockScenario, invoiceNumber: string | null = "INV-2026-0042"): PaymentGateway {
  const paid = (key: keyof typeof DETAILS): GatewayOutcome => ({
    kind: "paid",
    details: {
      ...DETAILS[key],
      reference: "pay_MockDemo000001",
      invoiceNumber,
      paidAt: new Date().toISOString(),
    },
  });

  return {
    async prepare() {
      await sleep(1200);
    },
    async open(hint) {
      switch (scenario) {
        case "upi":
          hint("Approve the request in your UPI app");
          await sleep(3500);
          return paid("upi");
        case "netbanking":
          hint("Complete the payment on your bank's page");
          await sleep(3000);
          return paid("netbanking");
        case "wallet":
          await sleep(2500);
          return paid("wallet");
        case "failed":
          await sleep(2500);
          return { kind: "failed", reason: "The bank declined the payment. You have not been charged." };
        case "cancelled":
          await sleep(2000);
          return { kind: "cancelled" };
        default:
          await sleep(2500);
          return paid("card");
      }
    },
    async confirm(outcome) {
      // "slow-confirm" shows the "Confirming..." state lasting longer (webhook not yet arrived).
      await sleep(scenario === "slow-confirm" ? 6000 : 1500);
      return outcome;
    },
  };
}
