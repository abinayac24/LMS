import { useMemo, useState } from "react";
import { PaymentStage } from "./PaymentStage";
import { createMockGateway, type MockScenario } from "./mockGateway";
import type { StageOrder } from "./types";

/**
 * Development-only page (route exists only when import.meta.env.DEV) to review the animation with a
 * fake gateway. No server call, no money, no real payment window.
 */
const ORDER: StageOrder = {
  institution: "Horizon University",
  title: "Pro plan, 12 months",
  invoiceNumber: null,
  lines: [
    { label: "Pro plan (12 months)", amount: "₹50,000.00" },
    { label: "GST 18%", amount: "₹9,000.00" },
  ],
  total: "₹59,000.00",
  currency: "INR",
};

const SCENARIOS: { key: MockScenario; label: string }[] = [
  { key: "card", label: "Card succeeds" },
  { key: "upi", label: "UPI succeeds (waits for app)" },
  { key: "netbanking", label: "Net banking succeeds" },
  { key: "wallet", label: "Wallet succeeds" },
  { key: "slow-confirm", label: "Succeeds, slow confirmation" },
  { key: "failed", label: "Payment fails" },
  { key: "cancelled", label: "Payer cancels" },
];

export function PaymentStageDevPage() {
  const [scenario, setScenario] = useState<MockScenario | null>(null);
  const [last, setLast] = useState<string | null>(null);
  const gateway = useMemo(() => (scenario ? createMockGateway(scenario) : null), [scenario]);

  if (scenario && gateway) {
    return (
      <div style={{ minHeight: "100vh", display: "flex", alignItems: "center", justifyContent: "center", background: "#f7f9fd" }}>
        <PaymentStage
          order={ORDER}
          gateway={gateway}
          onBack={() => {
            setLast("Went back from the summary");
            setScenario(null);
          }}
          onFinished={(r) => {
            setLast(`Finished: ${r}`);
            setScenario(null);
          }}
        />
      </div>
    );
  }

  return (
    <div style={{ maxWidth: 520, margin: "60px auto", padding: 24, fontFamily: "Inter Variable, Inter, sans-serif" }}>
      <h1 style={{ fontSize: 22, fontWeight: 600, marginBottom: 8 }}>Payment animation (mock gateway)</h1>
      <p style={{ color: "#6b7280", fontSize: 14, marginBottom: 20 }}>
        Development preview only. Nothing is charged and no server is called. Pick an outcome, then press Pay.
      </p>
      <div style={{ display: "grid", gap: 10 }}>
        {SCENARIOS.map((s) => (
          <button
            key={s.key}
            type="button"
            onClick={() => setScenario(s.key)}
            style={{ textAlign: "left", padding: "12px 16px", border: "1px solid #e5e7eb", borderRadius: 8, background: "white", cursor: "pointer" }}
          >
            {s.label}
          </button>
        ))}
      </div>
      {last && <p style={{ marginTop: 20, fontSize: 13, color: "#475569" }}>{last}</p>}
    </div>
  );
}
